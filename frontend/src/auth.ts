import Keycloak from 'keycloak-js';

export class Session {
  constructor(private adapter: Keycloak) {}
  get authenticated() { return Boolean(this.adapter.authenticated); }
  async token(): Promise<string> {
    try { await this.adapter.updateToken(30); if (!this.adapter.token) throw new Error(); return this.adapter.token; }
    catch { this.adapter.clearToken(); throw new Error('Sign in again. Your session could not be refreshed.'); }
  }
  login() { return this.adapter.login({redirectUri:'https://localhost:8443/'}); }
  async logout() {
    const hint=this.adapter.idToken;
    this.adapter.clearToken();
    const form=document.createElement('form');
    form.method='POST';form.action='https://localhost:8443/auth/realms/resolve/protocol/openid-connect/logout';form.hidden=true;
    const fields:Record<string,string>={client_id:'resolve-web',post_logout_redirect_uri:'https://localhost:8443/'};
    if(hint)fields.id_token_hint=hint;
    for(const [name,value] of Object.entries(fields)){const input=document.createElement('input');input.type='hidden';input.name=name;input.value=value;form.appendChild(input);}
    document.body.appendChild(form);
    try {form.submit();} finally {form.remove();}
  }
}
export async function bootIdentity(): Promise<Session | null> {
  if (location.origin !== 'https://localhost:8443') return null;
  const response=await fetch('/api/v1/auth-config',{signal:AbortSignal.timeout(10000),cache:'no-store'});
  if (!response.ok) throw new Error('Authentication configuration unavailable.');
  const config=await response.json();
  if (config.mode!=='oidc') return null;
  const adapter=new Keycloak({url:'https://localhost:8443/auth',realm:'resolve',clientId:'resolve-web'});
  await adapter.init({pkceMethod:'S256',checkLoginIframe:false,responseMode:'query',flow:'standard'});
  return new Session(adapter);
}
