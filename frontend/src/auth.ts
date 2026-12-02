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
    let target;
    try {target=this.adapter.createLogoutUrl({redirectUri:'https://localhost:8443/'});}
    finally {this.adapter.clearToken();}
    location.assign(await target);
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
