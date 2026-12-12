/**
 * The Solution button of an official problem AMC Guide has not written up.
 *
 * Its solution was written by the AI while the problem was open
 * (backend/amc/writeups.py) and kept only if it reached the official answer,
 * so a press shows it at once; one still being written is waited for. With no
 * model key set, or none that held up, the solutions on AoPS are linked.
 */
import { useState } from 'react';
import { Solution } from './bits';
import { useApi } from '@/hooks';
import { amc, type WrittenSolution as Written } from '@/services/amc';

export function WrittenSolution({ problemId, aopsUrl, stepwise }: {
  problemId: string; aopsUrl?: string | null; stepwise: boolean;
}) {
  const { data: status } = useApi(() => amc.aiStatus(), []);
  const [written, setWritten] = useState<Written | null>(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  const aops = aopsUrl && (
    <a className="am-link" href={aopsUrl} target="_blank" rel="noreferrer">Solutions on AoPS ↗</a>
  );

  async function press() {
    if (written) {
      setOpen((v) => !v);
      return;
    }
    setBusy(true);
    setMessage('');
    try {
      const reply = await amc.solution(problemId);
      if (reply.success) {
        setWritten(reply);
        setOpen(true);
      } else {
        setMessage(reply.message);
      }
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'The solution did not load. Try again.');
    } finally {
      setBusy(false);
    }
  }

  if (status && !status.available) {
    return <p className="am-written-note">Official problem: no AMC Guide write-up yet. {aops}</p>;
  }
  return (
    <section className="am-written" aria-label="Solution">
      <div className="am-written-bar">
        <button type="button" className="am-btn am-btn-primary" disabled={busy || !status} aria-expanded={open}
                onClick={() => void press()}>
          {busy ? 'Finishing the solution…' : open ? 'Hide solution' : 'Solution'}
        </button>
        {aops}
      </div>
      {message && <p className="am-error" role="status">{message}</p>}
      {written && open && (
        <>
          <Solution solution={written.solution} insight={written.insight} trap={written.trap} stepwise={stepwise} />
          <p className="am-written-note">Written by AI. Its answer matches the official key.</p>
        </>
      )}
    </section>
  );
}
