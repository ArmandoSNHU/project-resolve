import React from 'react';
import {afterEach,expect,test,vi} from 'vitest';
import {act,cleanup,fireEvent,render,screen} from '@testing-library/react';
import {LabClient} from './api';
import DeliveryPanel from './DeliveryPanel';
afterEach(cleanup);
const snapshot={enabled:true,checked_at:'2026-12-02T23:00:00Z',counts:{pending:0,inflight:0,delivered:3,dead:0},deliveries:[{event_id:'event-fixture',status:'delivered',attempts:1,last_result:'accepted',updated_at:'2026-12-02T23:00:00Z'}]};
test('delivery view displays measured metadata without claiming receiver health',async()=>{
 render(<DeliveryPanel client={{request:vi.fn().mockResolvedValue(snapshot)} as unknown as LabClient}/>);
 expect(await screen.findByText('Enabled')).toBeTruthy();
 expect(screen.getByText('Acknowledged')).toBeTruthy();
 expect(screen.queryByText(/healthy/i)).toBeNull();
 expect(screen.getByRole('button',{name:'Refresh deliveries'})).toBeTruthy();
});
test('failed refresh removes prior metadata instead of keeping stale success',async()=>{
 const request=vi.fn().mockResolvedValueOnce(snapshot).mockRejectedValueOnce(new Error('Private upstream'));
 render(<DeliveryPanel client={{request} as unknown as LabClient}/>);
 await screen.findByText('Enabled');fireEvent.click(screen.getByRole('button',{name:'Refresh deliveries'}));
 expect(await screen.findByRole('alert')).toBeTruthy();expect(screen.queryByText('Acknowledged')).toBeNull();expect(screen.queryByText('Private upstream')).toBeNull();
});
test('late tenant response cannot cross workspace boundary',async()=>{
 let finish!:(value:unknown)=>void;
 const old={request:()=>new Promise(resolve=>{finish=resolve;})} as unknown as LabClient;
 const {rerender}=render(<DeliveryPanel client={old}/>);
 rerender(<DeliveryPanel client={null}/>);
 await act(async()=>finish(snapshot));expect(screen.queryByText('Enabled')).toBeNull();
});
