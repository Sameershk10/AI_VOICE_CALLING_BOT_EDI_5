import { useSyncExternalStore } from 'react';
import { MOCK_CALLS, MOCK_AGENTS, MOCK_DAILY_VOLUME, MOCK_AGENT_DURATION } from '../data/mockData';
import type { Call, Agent, DailyVolume, AgentDuration, OverviewStats } from '../types';

type Source = 'loading' | 'live' | 'mock';
type Snapshot = {
  source: Source; calls: Call[]; agents: Agent[]; volume: DailyVolume[];
  duration: AgentDuration[]; stats: OverviewStats;
};
type ApiCall = {
  id: number; customer_id: number; call_status: string; call_duration_seconds: number | null;
  started_at: string | null; created_at: string; transcript: string | null; outcome_notes: string | null;
};
type ApiCustomer = { id: number; phone_number: string };
type Page<T> = { total: number; items: T[] };
const base = (import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '')).replace(/\/$/, '');

function statsFor(calls: Call[]): OverviewStats {
  const completed = calls.filter(c => c.status === 'completed').length;
  return {
    totalCalls: calls.length, completedCalls: completed,
    failedCalls: calls.filter(c => c.status === 'failed').length,
    inProgressCalls: calls.filter(c => c.status === 'in-progress').length,
    successRate: calls.length ? Math.round(100 * completed / calls.length) : 0,
  };
}
const fallback: Snapshot = {
  source: 'mock', calls: MOCK_CALLS, agents: MOCK_AGENTS, volume: MOCK_DAILY_VOLUME,
  duration: MOCK_AGENT_DURATION, stats: statsFor(MOCK_CALLS),
};
let snapshot: Snapshot = { ...fallback, source: 'loading' };
const listeners = new Set<() => void>();
let timer: ReturnType<typeof setInterval> | undefined;
let pending = false;

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(base + path, { signal });
  if (!response.ok) throw new Error('API unavailable');
  return response.json() as Promise<T>;
}
async function pages<T>(path: string, signal: AbortSignal): Promise<T[]> {
  const items: T[] = [];
  let total = Infinity;
  while (items.length < total) {
    const page = await get<Page<T>>(`${path}?skip=${items.length}&limit=500`, signal);
    total = page.total;
    if (!page.items.length) break;
    items.push(...page.items);
  }
  return items;
}
async function refresh() {
  if (pending) return;
  pending = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 8000);
  try {
    const [logs, customers, health] = await Promise.all([
      pages<ApiCall>('/calls', controller.signal),
      pages<ApiCustomer>('/customers', controller.signal),
      get<{ components: { voice_engine: string }; max_concurrent_calls: number }>('/health', controller.signal),
    ]);
    const phones = new Map(customers.map(c => [c.id, c.phone_number]));
    const calls: Call[] = logs.map(log => ({
      id: String(log.id), phoneNumber: phones.get(log.customer_id) || String(log.customer_id),
      agentId: 'voice-engine', agentName: 'Voice engine',
      status: log.call_status === 'in_progress' ? 'in-progress' :
        log.call_status === 'completed' ? 'completed' : log.call_status === 'queued' ? 'queued' : 'failed',
      duration: Math.round(log.call_duration_seconds || 0), timestamp: log.started_at || log.created_at,
      notes: log.outcome_notes || undefined, transcriptPlaceholder: log.transcript || undefined,
    }));
    const stats = statsFor(calls);
    const agents: Agent[] = [{
      id: 'voice-engine', name: 'Voice engine',
      status: health.components.voice_engine !== 'online' ? 'offline' :
        stats.inProgressCalls >= health.max_concurrent_calls ? 'busy' : 'online',
      activeCalls: stats.inProgressCalls, maxCalls: health.max_concurrent_calls || 1,
      uptime: null, lastSeen: new Date().toISOString(),
    }];
    const volume: DailyVolume[] = Array.from({ length: 14 }, (_, i) => {
      const day = new Date(); day.setDate(day.getDate() - (13 - i));
      const matching = calls.filter(c => new Date(c.timestamp).toDateString() === day.toDateString());
      return { date: day.toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
        calls: matching.length, completed: matching.filter(c => c.status === 'completed').length,
        failed: matching.filter(c => c.status === 'failed').length };
    });
    const durations = calls.filter(c => c.duration > 0);
    const duration: AgentDuration[] = durations.length ? [{
      agentName: 'Voice engine',
      avgDuration: Math.round(durations.reduce((sum, c) => sum + c.duration, 0) / durations.length),
    }] : [];
    snapshot = { source: 'live', calls, agents, volume, duration, stats };
  } catch {
    snapshot = fallback;
  } finally {
    clearTimeout(timeout);
    pending = false;
    listeners.forEach(listener => listener());
  }
}
function subscribe(listener: () => void) {
  listeners.add(listener);
  if (!timer) { void refresh(); timer = setInterval(() => void refresh(), 15000); }
  return () => {
    listeners.delete(listener);
    if (!listeners.size && timer) { clearInterval(timer); timer = undefined; }
  };
}
function useSnapshot() { return useSyncExternalStore(subscribe, () => snapshot); }
function state<T>(data: T, source: Source) { return { data, loading: source === 'loading', error: null }; }
export function useDataSource() { return useSnapshot().source; }
export function useOverviewStats() { const s = useSnapshot(); return state(s.stats, s.source); }
export function useCalls() { const s = useSnapshot(); return state(s.calls, s.source); }
export function useAgents() { const s = useSnapshot(); return state(s.agents, s.source); }
export function useActiveCalls() { const s = useSnapshot(); return state(s.calls.filter(c => c.status === 'in-progress'), s.source); }
export function useDailyVolume() { const s = useSnapshot(); return state(s.volume, s.source); }
export function useAgentDuration() { const s = useSnapshot(); return state(s.duration, s.source); }
