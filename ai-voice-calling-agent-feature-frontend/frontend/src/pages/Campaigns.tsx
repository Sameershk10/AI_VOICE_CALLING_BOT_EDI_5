import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { api, json } from '../api';

type Campaign = { id: number; name: string; product_name: string; status: string };
const initial = { name: '', product_name: '', product_description: '', price: '',
  benefits: '', target_audience: '', pitch_script: '', language: 'en' };
export default function Campaigns() {
  const [items, setItems] = useState<Campaign[]>([]);
  const [form, setForm] = useState(initial);
  const [message, setMessage] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let active = true;
    api<{items: Campaign[]}>('/campaigns?limit=500')
      .then(data => { if (active) setItems(data.items); })
      .catch(() => { if (active) setMessage('Backend unavailable.'); });
    return () => { active = false; };
  }, [revision]);
  async function create(e: FormEvent) {
    e.preventDefault();
    try {
      await api('/campaigns', json('POST', form)); setForm(initial);
      setMessage('Campaign created.'); setRevision(n => n + 1);
    } catch (error) { setMessage(String(error)); }
  }
  async function action(id: number, operation: string) {
    try {
      await api(`/campaigns/${id}/${operation}`, { method: 'POST' });
      setMessage(`Campaign ${operation} requested.`); setRevision(n => n + 1);
    } catch (error) { setMessage(String(error)); }
  }
  return <section className="space-y-4">
    <h2 className="text-xl font-semibold">Campaigns</h2>
    <form onSubmit={e => void create(e)} className="bg-white border rounded-xl p-4 grid gap-3 sm:grid-cols-2">
      {(Object.keys(initial) as (keyof typeof initial)[]).map(key =>
        <label key={key} className="text-sm">{key.replace(/_/g, ' ')}
          <input required={key !== 'benefits' && key !== 'target_audience'} className="block w-full border rounded p-2"
            value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} />
        </label>)}
      <button className="bg-indigo-600 text-white rounded px-4 py-2">Create campaign</button>
    </form>
    <p role="status" className="text-sm">{message}</p>
    {items.map(c => <div key={c.id} className="bg-white border rounded-xl p-4 flex flex-wrap gap-3 items-center">
      <span className="flex-1">{c.name} · {c.product_name} · {c.status}</span>
      {c.status !== 'active' && <button onClick={() => void action(c.id, 'start')}>Start</button>}
      {c.status === 'active' && <>
        <button onClick={() => void action(c.id, 'run')}>Run consenting calls</button>
        <button onClick={() => void action(c.id, 'stop')}>Pause</button>
      </>}
    </div>)}
  </section>;
}
