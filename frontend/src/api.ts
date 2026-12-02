export type Ticket = { id: string; tenant_id: string; title: string; description: string; severity: 'S1' | 'S2' | 'S3'; status: 'open' | 'investigating' | 'resolved'; created_at: string; updated_at: string };
export type Service = { name: string; status: string };
export type Organization = {id: string; tenant_id: string; display_name: string; timezone: 'UTC' | 'America/Chicago' | 'Europe/London'; default_severity: Ticket['severity']; version: number; updated_at?: string};
export type OrganizationInput = Pick<Organization, 'display_name' | 'timezone' | 'default_severity' | 'version'>;
export type Membership = {tenant_id:string;role:string};
export type IdentityProfile = {auth_mode:string;subject?:string;memberships?:Membership[];organization?:string;tenant_id?:string};
export type Snapshot = { tickets: Ticket[]; organization: string; tenant_id: string; services: Service[]; checked_at: string | null; profile: Organization; role?:string };
export type NewTicket = Pick<Ticket, 'title' | 'description' | 'severity'>;
export class LabClient {
  constructor(private base: string, private token: string | (()=>Promise<string>), private tenant?:string, private reason?:string) {
    const url = new URL(base || '/', location.origin);
    if (!['localhost', '127.0.0.1', '[::1]'].includes(new URL(location.origin).hostname)) {
      throw new Error('Open the local dashboard to use bootstrap credentials. Hosted Pages mode is demo-only in Phase 1.');
    }
    if (url.origin !== location.origin || url.username || url.password || url.search || url.hash || url.pathname !== '/') {
      throw new Error('Phase 1 requires a same-origin API with no credentials, query or path in the URL.');
    }
    this.base = url.origin;
  }
  async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const token = typeof this.token==='function' ? await this.token() : this.token;
    const context:Record<string,string>={};
    if(this.tenant)context['X-Resolve-Tenant']=this.tenant;
    if(this.reason)context['X-Resolve-Support-Reason']=this.reason;
    const response = await fetch(`${this.base.replace(/\/$/, '')}${path}`, {
      ...options, signal: AbortSignal.timeout(10000),
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, ...context, ...options.headers },
    });
    if (response.status === 409) throw new Error('Configuration changed. Copy your draft, then use Refresh signals and review before saving again.');
    if (!response.ok) throw new Error(`Lab request failed (${response.status}). Check credentials and service readiness.`);
    if (response.status === 204) return undefined as T;
    return response.json();
  }
  async snapshot(): Promise<Snapshot> {
    const [me, tickets, health, profile] = await Promise.all([
      this.request<IdentityProfile>('/api/v1/me'),
      this.request<Ticket[]>('/api/v1/tickets'),
      this.request<{services: Service[]; checked_at: string}>('/api/v1/services'),
      this.request<Organization>('/api/v1/organization'),
    ]);
    return { organization: profile.display_name,tenant_id:profile.tenant_id, tickets, ...health, profile,role:me.memberships?.find(m=>m.tenant_id===profile.tenant_id)?.role };
  }
  create(data: NewTicket) { return this.request<Ticket>('/api/v1/tickets', { method: 'POST', body: JSON.stringify(data) }); }
  update(id: string, status: Ticket['status']) { return this.request<Ticket>(`/api/v1/tickets/${id}`, { method: 'PATCH', body: JSON.stringify({status}) }); }
  saveOrganization(data: OrganizationInput) { return this.request<Organization>('/api/v1/organization', {method:'PUT', body:JSON.stringify(data)}); }
}
export function demoSnapshot(): Snapshot {
  const now = new Date().toISOString();
  return { organization: 'Northstar Parts', tenant_id: 'northstar', checked_at: null,
    profile: {id:'demo-northstar',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:1},
    services: ['API', 'PostgreSQL', 'Redis'].map(name => ({ name, status: 'example' })),
    tickets: [
      { id: 'DEMO-1042', title: 'Partner delivery needs investigation', description: 'Illustrative customer ticket. No fault has been injected. Follow the delivery path and gather evidence before forming a hypothesis.', severity: 'S2', status: 'investigating' },
      { id: 'DEMO-1041', title: 'Review customer access configuration', description: 'Illustrative onboarding request for a synthetic customer. Enterprise SSO is planned for Phase 2.', severity: 'S3', status: 'open' },
      { id: 'DEMO-1040', title: 'Validate the implementation checklist', description: 'Illustrative acceptance task. A verified implementation requires real service and isolation evidence.', severity: 'S3', status: 'open' },
    ].map(t => ({...t, tenant_id: 'northstar', created_at: now, updated_at: now}) as Ticket),
  };
}
