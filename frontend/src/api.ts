export type Ticket = { id: string; tenant_id: string; title: string; description: string; severity: 'S1' | 'S2' | 'S3'; status: 'open' | 'investigating' | 'resolved'; created_at: string; updated_at: string };
export type Service = { name: string; status: string };
export type Snapshot = { tickets: Ticket[]; organization: string; tenant_id: string; services: Service[]; checked_at: string | null };
export type NewTicket = Pick<Ticket, 'title' | 'description' | 'severity'>;
export class LabClient {
  constructor(private base: string, private token: string) {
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
    const response = await fetch(`${this.base.replace(/\/$/, '')}${path}`, {
      ...options, signal: AbortSignal.timeout(10000),
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${this.token}`, ...options.headers },
    });
    if (!response.ok) throw new Error(`Lab request failed (${response.status}). Check credentials and service readiness.`);
    return response.json();
  }
  async snapshot(): Promise<Snapshot> {
    const [me, tickets, health] = await Promise.all([
      this.request<{organization: string; tenant_id: string}>('/api/v1/me'),
      this.request<Ticket[]>('/api/v1/tickets'),
      this.request<{services: Service[]; checked_at: string}>('/api/v1/services'),
    ]);
    return { ...me, tickets, ...health };
  }
  create(data: NewTicket) { return this.request<Ticket>('/api/v1/tickets', { method: 'POST', body: JSON.stringify(data) }); }
  update(id: string, status: Ticket['status']) { return this.request<Ticket>(`/api/v1/tickets/${id}`, { method: 'PATCH', body: JSON.stringify({status}) }); }
}
export function demoSnapshot(): Snapshot {
  const now = new Date().toISOString();
  return { organization: 'Northstar Parts', tenant_id: 'northstar', checked_at: null,
    services: ['API', 'PostgreSQL', 'Redis'].map(name => ({ name, status: 'example' })),
    tickets: [
      { id: 'DEMO-1042', title: 'Partner delivery needs investigation', description: 'Illustrative customer ticket. No fault has been injected. Follow the delivery path and gather evidence before forming a hypothesis.', severity: 'S2', status: 'investigating' },
      { id: 'DEMO-1041', title: 'Review customer access configuration', description: 'Illustrative onboarding request for a synthetic customer. Enterprise SSO is planned for Phase 2.', severity: 'S3', status: 'open' },
      { id: 'DEMO-1040', title: 'Validate the implementation checklist', description: 'Illustrative acceptance task. A verified implementation requires real service and isolation evidence.', severity: 'S3', status: 'open' },
    ].map(t => ({...t, tenant_id: 'northstar', created_at: now, updated_at: now}) as Ticket),
  };
}
