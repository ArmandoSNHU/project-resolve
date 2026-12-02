import {test,expect,vi} from 'vitest';
import {bootIdentity, Session} from './auth';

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

test('logout clears credentials even when logout URL creation fails',async()=>{
 const adapter={idToken:'test-id-token',logout:vi.fn().mockRejectedValue(new Error('unavailable')),createLogoutUrl:vi.fn().mockRejectedValue(new Error('unavailable')),clearToken:vi.fn()};
 const session=new Session(adapter as never);
 await expect(session.logout()).rejects.toThrow('unavailable');
 expect(adapter.clearToken).toHaveBeenCalled();
});
