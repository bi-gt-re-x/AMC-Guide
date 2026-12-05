/** A row of choices, one on: the Settings page's picker for a setting with a few values. */
export function Segmented<T extends string | number>({
  value,
  options,
  onPick,
  busy,
  label,
  disabled = false,
}: {
  value: T;
  options: readonly { value: T; label: string }[];
  onPick: (value: T) => void;
  busy: boolean;
  label: string;
  disabled?: boolean;
}) {
  return (
    <div className="st-seg" role="radiogroup" aria-label={label}>
      {options.map((option) => (
        <button
          key={String(option.value)}
          type="button"
          role="radio"
          aria-checked={value === option.value}
          className={`st-pick${value === option.value ? ' is-on' : ''}`}
          disabled={busy || disabled}
          onClick={() => {
            if (value !== option.value) onPick(option.value);
          }}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
