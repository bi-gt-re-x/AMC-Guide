/**
 * "How sure are you?" beside an answer not checked yet (backend/amc/confidence.py).
 * Optional: a second tap takes the mark back. `nudge` is shown once Certain is
 * picked where Certain has often been wrong.
 */
import type { ConfidenceId } from '@/services/amc';

export const CONFIDENCE: { id: ConfidenceId; label: string }[] = [
  { id: 'certain', label: 'Certain' },
  { id: 'somewhat', label: 'Somewhat confident' },
  { id: 'guessed', label: 'Guessed' },
];

export function ConfidencePick({ value, onChange, nudge }: {
  value: ConfidenceId | '';
  onChange: (next: ConfidenceId | '') => void;
  nudge?: string | null;
}) {
  return (
    <div className="am-sure">
      <span className="am-sure-ask">How sure are you? <span className="am-muted">(optional)</span></span>
      <div className="am-chips" role="group" aria-label="How sure are you?">
        {CONFIDENCE.map((c) => (
          <button key={c.id} type="button" className={`am-chip${value === c.id ? ' is-on' : ''}`}
                  aria-pressed={value === c.id} onClick={() => onChange(value === c.id ? '' : c.id)}>
            {c.label}
          </button>
        ))}
      </div>
      {value === 'certain' && nudge && <p className="am-sure-nudge" role="status">{nudge}</p>}
    </div>
  );
}
