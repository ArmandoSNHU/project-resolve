"""Back up an owned Kubernetes database and prove restoration into a new disposable database."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import uuid
import kube
import kube_app

ROOT=Path(__file__).resolve().parents[1]

def validate_database(name):
    if name not in ('resolve','keycloak'):raise ValueError('Unapproved source database')

def validate_restore(name):
    if not re.fullmatch(r'resolve_k1_restore_[0-9a-f]{16}',name):raise ValueError('Unsafe restore database')

def validate_pod(pod,uid):
    owners=pod['metadata'].get('ownerReferences',[])
    if len(owners)!=1 or owners[0].get('kind')!='StatefulSet' or owners[0].get('name')!='postgres' or owners[0].get('uid')!=uid:raise ValueError('Unowned PostgreSQL pod')

def guard():
    kube_app.guard();record=kube_app.state()
    validate_pod(json.loads(kube.raw_kubectl('get','pod','postgres-0','-o','json')),record['resources'].get('StatefulSet/postgres'))

def sql(database,query):
    guard()
    return kube.raw_kubectl('exec','postgres-0','--','psql','-v','ON_ERROR_STOP=1','-U','resolve_admin','-d',database,'-Atc',query).decode().strip()

def counts(database,source):
    tables=('organizations','tickets','memberships','onboarding_state','audit_events') if source=='resolve' else ('realm','user_entity','client','credential')
    query='SELECT '+','.join('(SELECT count(*) FROM '+table+')' for table in tables)+';'
    return [int(x) for x in sql(database,query).split('|')]

def copy_archive(path,remote):
    guard();kube.raw_kubectl('cp',path.relative_to(ROOT).as_posix(),kube.NAME+'/postgres-0:'+remote,timeout=120)


def backup_restore(source):
    validate_database(source);guard()
    folder=ROOT/'backups/kubernetes'
    if folder.resolve()!=folder.absolute():raise ValueError('Linked backup directory refused')
    folder.parent.mkdir(mode=0o700,exist_ok=True);folder.mkdir(mode=0o700,exist_ok=True)
    suffix=uuid.uuid4().hex[:16];target='resolve_k1_restore_'+suffix;validate_restore(target)
    path=folder/(source+'-'+suffix+'.dump');remote='/tmp/resolve-k1-'+suffix+'.dump'
    before=counts(source,source)
    guard();payload=kube.raw_kubectl('exec','postgres-0','--','pg_dump','-U','resolve_admin','-d',source,'--format=custom','--no-owner','--no-acl',timeout=120)
    if not payload.startswith(b'PGDMP'):raise ValueError('Invalid backup header')
    with path.open('xb') as output:output.write(payload)
    os.chmod(path,0o600)
    if counts(source,source)!=before:raise ValueError('Source counts changed during backup; backup retained')
    # Source is never a restore target. A failed disposable restore is retained.
    if sql('postgres',"SELECT count(*) FROM pg_database WHERE datname='"+target+"';")!='0':raise ValueError('Restore target already exists')
    sql('postgres','CREATE DATABASE '+target+';')
    copy_archive(path,remote)
    guard();kube.raw_kubectl('exec','postgres-0','--','pg_restore','-U','resolve_admin','--no-owner','--no-acl','--exit-on-error','-d',target,remote,timeout=120)
    restored=counts(target,source)
    if before!=restored:raise ValueError('Restore counts differ; disposable database retained')
    validate_restore(target);sql('postgres','DROP DATABASE '+target+';')
    guard();kube.raw_kubectl('exec','postgres-0','--','rm','--',remote)
    return {'database':source,'backup_retained':True,'restored_counts_match':True,'counts':restored,'archive_sha256':hashlib.sha256(payload).hexdigest(),'disposable_database_removed':True}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('database',choices=['resolve','keycloak'])
    group=parser.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--dry-run',action='store_true');args=parser.parse_args(argv)
    if not args.run:print(json.dumps({'dry_run':True,'source':args.database,'restore_target':'new disposable database','source_overwritten':False}));return 0
    try:print(json.dumps(backup_restore(args.database)));return 0
    except Exception:
        print('Kubernetes backup verification failed; source and backup retained; raw output withheld.');return 1

if __name__=='__main__':raise SystemExit(main())
