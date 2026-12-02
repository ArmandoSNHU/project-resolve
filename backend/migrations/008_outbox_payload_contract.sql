ALTER TABLE outbox_events ADD CONSTRAINT outbox_payload_contract CHECK(coalesce(
 payload ?& ARRAY['event_id','event_type','tenant_id','ticket_id','severity','status','occurred_at']
 AND payload - ARRAY['event_id','event_type','tenant_id','ticket_id','severity','status','occurred_at'] = '{}'::jsonb
 AND jsonb_typeof(payload->'event_id')='string'
 AND jsonb_typeof(payload->'event_type')='string'
 AND jsonb_typeof(payload->'tenant_id')='string'
 AND jsonb_typeof(payload->'ticket_id')='string'
 AND jsonb_typeof(payload->'severity')='string'
 AND jsonb_typeof(payload->'status')='string'
 AND jsonb_typeof(payload->'occurred_at')='string'
 AND payload->>'severity' IN ('S1','S2','S3')
 AND payload->>'status'='open'
 AND length(payload->>'occurred_at') BETWEEN 20 AND 40,false));
