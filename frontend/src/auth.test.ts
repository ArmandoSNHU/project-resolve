import {test,expect,vi} from 'vitest';
import {bootIdentity, Session} from './auth';
import Keycloak from 'keycloak-js';
vi.mock('keycloak-js',()=>({default:vi.fn(function(){return {init:vi.fn().mockResolvedValue(false)};})}));

test('hosted demo never initializes identity or fetches config',async()=>{
 vi.stubGlobal('location',{origin:'https://portfolio.example'});
 const fetch=vi.fn();vi.stubGlobal('fetch',fetch);
 try {expect(await bootIdentity()).toBeNull();expect(fetch).not.toHaveBeenCalled();}finally{vi.unstubAllGlobals();}
});
test('refresh failure clears tokens and does not return stale credentials',async()=>{
 const adapter={token:'old',authenticated:true,updateToken:vi.fn().mockRejectedValue(new Error()),clearToken:vi.fn()};
 const session=new Session(adapter as never);
 await expect(session.token()).rejects.toThrow(/Sign in/);
 expect(adapter.clearToken).toHaveBeenCalled();
});

test('logout posts the ID hint to the fixed endpoint after clearing tokens',async()=>{
 const adapter={idToken:'synthetic-id-token',createLogoutUrl:vi.fn().mockReturnValue('https://localhost:8443/auth/logout?id_token_hint=synthetic-id-token'),clearToken:vi.fn()};
 const submit=vi.spyOn(HTMLFormElement.prototype,'submit').mockImplementation(function(this:HTMLFormElement){
   expect(adapter.clearToken).toHaveBeenCalled();
   expect(this.method).toBe('post');
   expect(this.action).toBe('https://localhost:8443/auth/realms/resolve/protocol/openid-connect/logout');
   expect(new FormData(this).get('id_token_hint')).toBe('synthetic-id-token');
   expect(new FormData(this).get('post_logout_redirect_uri')).toBe('https://localhost:8443/');
 });
 try {await new Session(adapter as never).logout();expect(submit).toHaveBeenCalledOnce();}
 finally {submit.mockRestore();}
});

test('logout failure leaves credentials cleared and removes the temporary form',async()=>{
 const adapter={idToken:'synthetic-id-token',createLogoutUrl:vi.fn().mockRejectedValue(new Error('unavailable')),clearToken:vi.fn()};
 const submit=vi.spyOn(HTMLFormElement.prototype,'submit').mockImplementation(()=>{throw new Error('unavailable')});
 try {await expect(new Session(adapter as never).logout()).rejects.toThrow('unavailable');expect(adapter.clearToken).toHaveBeenCalled();expect(document.querySelector('form')).toBeNull();}
 finally {submit.mockRestore();}
});


test('Kubernetes login and logout stay on the approved9443 origin',async()=>{
 const adapter={login:vi.fn(),idToken:'synthetic-id-token',clearToken:vi.fn()};
 const session=new Session(adapter as never,'https://localhost:9443');
 session.login();expect(adapter.login).toHaveBeenCalledWith({redirectUri:'https://localhost:9443/'});
 const submit=vi.spyOn(HTMLFormElement.prototype,'submit').mockImplementation(function(this:HTMLFormElement){
   expect(this.action).toBe('https://localhost:9443/auth/realms/resolve/protocol/openid-connect/logout');
   expect(this.method).toBe('post');expect(new FormData(this).get('post_logout_redirect_uri')).toBe('https://localhost:9443/');
 });
 try{await session.logout();expect(submit).toHaveBeenCalledOnce();}finally{submit.mockRestore();}
 expect(()=>new Session(adapter as never,'https://unrelated.invalid')).toThrow();
});


test('Kubernetes identity bootstrap uses only its approved origin and PKCE',async()=>{
 vi.stubGlobal('location',{origin:'https://localhost:9443'});
 vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:true,json:async()=>({mode:'oidc'})}));
 try {
  expect(await bootIdentity()).toBeInstanceOf(Session);
  expect(Keycloak).toHaveBeenLastCalledWith({url:'https://localhost:9443/auth',realm:'resolve',clientId:'resolve-web'});
  const adapter=vi.mocked(Keycloak).mock.results.at(-1)!.value;
  expect(adapter.init).toHaveBeenCalledWith({pkceMethod:'S256',checkLoginIframe:false,responseMode:'query',flow:'standard'});
 }finally{vi.unstubAllGlobals();}
});
