import { useEffect, useState } from 'react';
import { api, json } from '../api';

type Customer = { id: number; name: string; phone_number: string; consent_status: string };
export default function Customers() {
  const [items, setItems] = useState<Customer[]>([]);
  const [message, setMessage] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let active = true;
    api<{items: Customer[]}>('/customers?limit=500')
      .then(data => { if (active) setItems(data.items); })
      .catch(() => { if (active) setMessage('Backend unavailable.'); });
    return () => { active = false; };
  }, [revision]);
  async function upload(file: File) {
    const form = new FormData(); form.append('file', file);
    try {
      const result = await api<{message: string}>('/customers/upload', { method: 'POST', body: form });
      setMessage(result.message); setRevision(n => n + 1);
    } catch (error) { setMessage(String(error)); }
  }
  async function consent(id: number, status: string) {
    try {
      await api(`/customers/${id}`, json('PUT', { consent_status: status }));
      setMessage('Consent status updated.'); setRevision(n => n + 1);
    } catch (error) { setMessage(String(error)); }
  }
  return <section className="space-y-4">
    <h2 className="text-xl font-semibold">Customers</h2>
    <label className="block text-sm">Upload customer CSV
      <input className="block mt-2" type="file" accept=".csv,text/csv" onChange={e => {
        const file = e.target.files?.[0]; if (file) void upload(file); e.target.value = '';
      }} />
    </label>
    <p role="status" className="text-sm">{message}</p>
    <div className="bg-white rounded-xl border overflow-x-auto">
      <table className="w-full text-left text-sm"><thead><tr><th className="p-3">Name</th>
        <th>Phone</th><th>Consent</th></tr></thead><tbody>
      {items.map(c => <tr key={c.id} className="border-t"><td className="p-3">{c.name}</td>
        <td>{c.phone_number}</td><td><select value={c.consent_status}
          onChange={e => void consent(c.id, e.target.value)}>
          {['pending', 'given', 'revoked'].map(s => <option key={s}>{s}</option>)}
        </select></td></tr>)}
      </tbody></table>
    </div>
  </section>;
}
