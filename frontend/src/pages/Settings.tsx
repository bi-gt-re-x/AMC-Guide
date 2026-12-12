/**
 * Settings.
 *
 * ## Declared, not written out
 *
 * The page is a list of sections, each a list of rows, each row a label, an
 * explanation and one control. Writing that as JSX would be nine hundred lines
 * of nearly-identical markup; declaring it means a new preference is an entry
 * in `sections` and the search, the nav, the deep link and the layout all pick
 * it up for free.
 *
 * ## Search is the reason the rows are data
 *
 * A settings page is found by name, not by browsing — nobody remembers which
 * tab "confirm before deleting" lives on. With every row carrying its own
 * words, the search is a filter over that list and the result is the matching
 * rows in place, under their own headings.
 *
 * ## Each control saves itself
 *
 * No Save button. A select writes on change, a text field on blur or Enter,
 * and the status line says which preference was written. The server writes
 * only the fields it is sent, so two controls can never overwrite each other.
 *
 * ## Every switch here does something
 *
 * That is the rule the page is held to. When AMC Guide became an AMC prep site
 * the productivity sections went with the pages that read them — start page,
 * tasks, calendar, streaks, notifications, analytics, the guided tour — and
 * what is left is the account, how the app looks, the export, and the danger
 * zone. A control that stores a value nothing looks at is worse than no
 * control: it is a promise the app quietly breaks.
 *
 * ## What is not here, and why
 *
 * No integrations, API keys, webhooks, notification schedules, leaderboards or
 * password changes. This app has no OAuth broker, no job runner, no second
 * account to rank against and no change-password endpoint — every one of those
 * would be a control that stores a value nothing reads. They are worth
 * building; they are not worth faking.
 *
 * ## The danger zone
 *
 * The last section is the only one whose controls remove things, and it is a
 * section of its own at the end of its own group for that reason: nothing
 * destructive is ever the next row down from a harmless one.
 *
 * Each of them asks first, in a dialog that says what will go and what will
 * survive — and the ones that cannot be undone ask for the account's username
 * to be typed out. That is not theatre. The server refuses those without
 * it (TYPED in backend/api/settings.py), so the typing is the confirmation
 * rather than a dialog's opinion of one, and a stray POST cannot delete an
 * account by arriving.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { ErrorState, Loading } from '@/components';
import { useApi, useAuth, useDocumentTitle, usePageEntrance, useSettings, useTheme } from '@/hooks';
import { settings as service } from '@/services';
import { REVIEW_SET_SIZES, type TechniquePlace } from '@/services/settings';

import type {
  Accent,
  Prefs,
  ProblemsSort,
  ProblemTextSize,
  ResetScope,
  Settings as Prefsheet,
  ThemeMode,
  ThemeSkin,
} from '@/services/settings';
import type { Theme } from '@/types';
import '@/styles/settings.css';
import { announceStatsChanged } from '@/utils/statsBus';
import { settingsExit } from '@/utils/settingsExit';
import { THEMES, ThemeCard } from '@/components/Settings/ThemePicker';
import { Segmented } from '@/components/Settings/Segmented';
import { usePlanRows } from '@/components/Settings/PlanRows';

/** Settings' "Show the technique at the top": where, in words. */
const TECHNIQUE_PLACE_LABELS: { value: TechniquePlace; label: string }[] = [
  { value: 'single', label: 'Problems on their own' }, { value: 'learn', label: 'Learn sets' },
  { value: 'practice', label: 'Practice sets' }, { value: 'timed', label: 'Timed sets' },
  { value: 'challenge', label: 'Challenge sets' }, { value: 'mixed', label: 'Mixed sets' },
  { value: 'review', label: 'Review sets' }, { value: 'weak', label: 'Weak-topic sets' },
];

const ACCENTS: { key: Accent; label: string; swatch: string }[] = [
  /* The built-in. Stored as 'violet', its name from before the paper look, but
     what every page has drawn with since is the sage, so that is what the
     swatch shows and what it is called. */
  { key: 'violet', label: 'Sage', swatch: '#5A745D' },
  { key: 'blue', label: 'Blue', swatch: '#2f6fd0' },
  { key: 'green', label: 'Green', swatch: '#1f8a54' },
  { key: 'amber', label: 'Amber', swatch: '#b8791f' },
  { key: 'rose', label: 'Rose', swatch: '#c0395f' },
  { key: 'slate', label: 'Slate', swatch: '#4a5568' },
  { key: 'graphite', label: 'Graphite', swatch: '#2C302E' },
];

/** A row's control, and the words the search matches it on. */
interface Item {
  id: string;
  label: string;
  hint: string;
  control: React.ReactNode;
  /** Set on rows that change or remove data. Drawn apart, at the end. */
  danger?: boolean;
  /** The control takes the row's full width, under the label. */
  wide?: boolean;
}

interface Section {
  id: string;
  label: string;
  group: string;
  items: Item[];
  /** A line under the heading, for a section that needs one. Two do. */
  note?: string;
}

function joined(iso: string): string {
  if (!iso) return 'Unknown';
  const when = new Date(iso);
  if (Number.isNaN(when.getTime())) return 'Unknown';
  return when.toLocaleDateString(undefined, { month: 'long', year: 'numeric' });
}

function Toggle({
  on,
  onFlip,
  busy,
  label,
  disabled = false,
}: {
  on: boolean;
  onFlip: () => void;
  busy: boolean;
  label: string;
  /** Off-limits for now (a channel while notifications are off). */
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      className={`st-toggle${on ? ' is-on' : ''}`}
      role="switch"
      aria-checked={on}
      aria-label={label}
      disabled={busy || disabled}
      onClick={onFlip}
    >
      <i aria-hidden="true" />
    </button>
  );
}

/** One of a few answers, side by side: the row's whole choice at a glance. */
/**
 * One of the things the danger zone can do. `loses` and `keeps` are both
 * required: a dialog that only says what it destroys leaves the reader to
 * guess what survives.
 */
interface Ask {
  scope: ResetScope;
  label: string;
  hint: string;
  /** The dialog's heading, and the word on the button that does it. */
  title: string;
  action: string;
  loses: string;
  keeps: string;
  /** Mirrors TYPED in backend/api/settings.py — the server refuses these
      without the account's username, whatever this dialog decides to ask. */
  typed?: boolean;
}

const ASKS: Ask[] = [
  {
    scope: 'preferences',
    label: 'Reset every preference',
    hint: 'Puts this page back to its defaults.',
    title: 'Reset every preference?',
    action: 'Reset preferences',
    loses: 'Every setting on this page goes back to its default: theme, color, motion and navigation.',
    keeps: "Your answers, review log, mock scores, study plan and profile picture don't change.",
  },
  {
    scope: 'amc',
    label: 'Reset your AMC progress',
    hint: 'Every answer, the review log, mock scores and the study plan.',
    title: 'Reset your AMC progress?',
    action: 'Reset progress',
    loses: 'Every answer you have given, your review log, every mock and logged score, and your study plan.',
    keeps: 'Your account, profile and preferences. The problems are all still there to do again.',
    typed: true,
  },
  {
    scope: 'account',
    label: 'Delete this account',
    hint: "Your account and everything in it, for good. You'll be signed out.",
    title: 'Delete this account?',
    action: 'Delete my account',
    loses: 'Everything above, your settings and the account itself. Your username frees up and nothing can come back.',
    keeps: 'Nothing. Export your data first if any of it matters. The export button is one section up.',
    typed: true,
  },
];

/**
 * The dialog the danger zone asks through.
 *
 * Modal on purpose, and it is the only modal on this page: everything else
 * here writes on change and can be changed straight back, and this is the one
 * place where "are you sure" is a real question rather than a speed bump.
 *
 * The typed confirmation is the account's own username, matched
 * case-insensitively — asking someone to reproduce their own capitalisation
 * under a red button is a test of typing, not of intent.
 */
function Confirm({
  ask,
  username,
  busy,
  failure,
  onClose,
  onGo,
}: {
  ask: Ask;
  username: string;
  busy: boolean;
  failure: string | null;
  onClose: () => void;
  onGo: (typed: string) => void;
}) {
  const [typed, setTyped] = useState('');
  const field = useRef<HTMLInputElement>(null);
  const go = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    // The field when there is one, the button when there is not — either way
    // the keyboard lands somewhere useful rather than behind the dialog.
    (ask.typed ? field.current : go.current)?.focus();
  }, [ask.typed]);

  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', key);
    return () => document.removeEventListener('keydown', key);
  }, [onClose]);

  const ready = !ask.typed || typed.trim().toLowerCase() === username.toLowerCase();

  return (
    <div className="st-ask" role="presentation" onMouseDown={onClose}>
      <div
        className="st-ask-card"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="st-ask-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <h2 id="st-ask-title">{ask.title}</h2>

        <p className="st-ask-line">
          <b>What goes.</b> {ask.loses}
        </p>
        <p className="st-ask-line is-kept">
          <b>What stays.</b> {ask.keeps}
        </p>

        {ask.typed && (
          <label className="st-ask-type">
            <span>
              Type <b>{username}</b> to confirm.
            </span>
            <input
              ref={field}
              className="st-input"
              value={typed}
              autoComplete="off"
              spellCheck={false}
              disabled={busy}
              onChange={(event) => setTyped(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && ready && !busy) onGo(typed);
              }}
            />
          </label>
        )}

        {failure && <p className="st-ask-bad">{failure}</p>}

        <div className="st-ask-row">
          <button type="button" className="st-btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button
            ref={go}
            type="button"
            className="st-btn is-danger"
            disabled={busy || !ready}
            onClick={() => onGo(typed)}
          >
            {busy ? 'Working…' : ask.action}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function Settings() {
  useDocumentTitle('Settings');

  const { section: routeSection } = useParams();
  const navigate = useNavigate();
  const { prefs, update, refresh } = useSettings();
  const { theme, setTheme } = useTheme();
  // One `useAuth` for both. `username` came from `useUserData` and cost the
  // account's whole task list to read a string — see hooks/useUserData.
  const { username, signOut } = useAuth();

  const call = useCallback(
    () =>
      username
        ? service.getSettings()
        : Promise.resolve({ success: false as const, message: 'Sign in to change your settings.' }),
    [username],
  );
  const { data, error, loading, reload, mutate } = useApi(call, [username]);
  const sheet: Prefsheet | null = data?.settings ?? null;

  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  /** The destructive action being asked about, or null. */
  const [ask, setAsk] = useState<Ask | null>(null);
  const [asking, setAsking] = useState(false);
  /** Kept apart from `failure`: one belongs in the dialog, one to the page. */
  const [askFailure, setAskFailure] = useState<string | null>(null);

  useEffect(() => {
    if (sheet) setName(sheet.name);
  }, [sheet]);

  /** The line beside the heading. Takes the whole sentence, not a noun: the
      danger zone reports what it did, and "Every task removed. saved" is not
      something anybody meant to write. */
  const flash = useCallback((message: string) => {
    setSaved(message);
    window.setTimeout(() => setSaved(null), 2600);
  }, []);

  /** The account-row half — name, theme, daily goal. */
  const saveSheet = useCallback(
    async (edit: Parameters<typeof service.saveSettings>[0], label: string) => {
      if (!username || busy) return;
      setBusy(true);
      setFailure(null);
      const result = await service.saveSettings(edit);
      setBusy(false);
      if (!result.success) {
        setFailure(result.message);
        if (sheet) setName(sheet.name);
        return;
      }
      mutate((current) => ({ ...current, settings: result.settings }));
      // The name, the theme and the daily goal live on the user row rather
      // than in the keyed half, so the provider's copy — which the dashboard
      // reads the goal from — does not hear about this save on its own.
      void refresh();
      flash(`${label} saved`);
    },
    [busy, flash, mutate, refresh, sheet, username],
  );

  /** The keyed half. Goes through the provider so every page sees it at once. */
  const savePref = useCallback(
    async (values: Partial<Prefs>, label: string) => {
      if (busy) return;
      setBusy(true);
      setFailure(null);
      const message = await update(values);
      setBusy(false);
      if (message) {
        setFailure(message);
        return;
      }
      flash(`${label} saved`);
    },
    [busy, flash, update],
  );

  /**
   * Running one of the danger zone's actions. See ASKS above.
   *
   * Everything the app is holding has to be told, and each in a different way:
   * the settings sheet on this page is re-read, the preferences the whole app
   * shares are re-read through the provider (a preferences reset changes them
   * all, and every page is reading them), and the rail is sent the same event a
   * completed task sends, because it carries the level and never re-reads on
   * its own — after a progress reset it would otherwise go on showing Level 12
   * over an account back at 1.
   *
   * Deleting the account is the one that does not come back here at all: the
   * server has already cleared the session, so the only honest next step is to
   * drop the local copy of who is signed in and leave for the landing page.
   */
  const runAsk = useCallback(
    async (scope: ResetScope, typed: string) => {
      if (!username || asking) return;
      setAsking(true);
      setAskFailure(null);
      const result = await service.resetData(scope, typed);
      if (!result.success) {
        setAsking(false);
        setAskFailure(result.message);
        return;
      }
      if (scope === 'account') {
        await signOut();
        navigate('/home', { replace: true });
        return;
      }
      setAsking(false);
      setAsk(null);
      await refresh();
      reload();
      announceStatsChanged();
      flash(result.message);
    },
    [asking, flash, navigate, refresh, reload, signOut, username],
  );

  /* Light and dark are stored on the account and drive the cookie; 'system'
     is a preference about *how* to choose, so it is kept alongside and the
     resolved colour is still written so a server-rendered page agrees. */
  const pickThemeMode = useCallback(
    (mode: ThemeMode) => {
      const resolved =
        mode === 'system'
          ? window.matchMedia('(prefers-color-scheme: dark)').matches
            ? 'dark'
            : 'light'
          : mode;
      setTheme(resolved);
      void saveSheet({ theme: resolved }, 'Theme');
      // Matching the device is a statement about light and dark, so it clears
      // any skin: a palette pins the base it was drawn against, and the two
      // preferences would otherwise be giving the theme opposite instructions.
      void savePref({ theme_mode: mode, theme_skin: '' }, 'Theme');
    },
    [savePref, saveSheet, setTheme],
  );

  /**
   * Pick one of the six.
   *
   * Three values move together and all three are written in one save: the
   * skin, the base it pins, and `theme_mode`, which is set to that base so the
   * device-matching toggle stops overriding it a moment later. Light and dark
   * are the same call with an empty skin, which is what makes them the two
   * cards that leave the accent row live.
   */
  const pickTheme = useCallback(
    (skin: ThemeSkin, base: Theme) => {
      setTheme(base);
      void saveSheet({ theme: base }, 'Theme');
      void savePref({ theme_skin: skin, theme_mode: base }, 'Theme');
    },
    [savePref, saveSheet, setTheme],
  );

  /** Whether a built palette is running, and which — the accent row's answer. */
  const skinned = Boolean(prefs.theme_skin);
  const skinLabel =
    THEMES.find((entry) => entry.skin && entry.skin === prefs.theme_skin)?.label ?? '';

  // Settings → Study plan: every part of the plan, each a row (components/Settings/PlanRows.tsx).
  const planRows = usePlanRows({ prefs, busy, flash, fail: setFailure, savePref });

  const sections: Section[] = useMemo(() => {
    if (!sheet) return [];
    const commitName = () => {
      const next = name.trim();
      if (next === sheet.name) return;
      void saveSheet({ name: next }, 'Display name');
    };

    return [
      {
        id: 'profile',
        label: 'Profile',
        group: 'Account',
        items: [
          {
            id: 'name',
            label: 'Display name',
            hint: 'What the dashboard greets you by.',
            control: (
              <input
                className="st-input"
                value={name}
                maxLength={60}
                placeholder={sheet.username}
                disabled={busy}
                onChange={(event) => setName(event.target.value)}
                onBlur={commitName}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') event.currentTarget.blur();
                  if (event.key === 'Escape') setName(sheet.name);
                }}
              />
            ),
          },
          {
            id: 'avatar',
            label: 'Profile picture',
            hint: 'Chosen from the menu under your avatar, top right.',
            control: <img className="st-avatar" src={sheet.avatar} alt="" />,
          },
          {
            id: 'username',
            label: 'Username',
            hint: "Can't be changed. Everything you've made is saved under it.",
            control: <span className="st-fixed">{sheet.username}</span>,
          },
          {
            id: 'email',
            label: 'Email',
            hint: 'Changing this means verifying the new address again.',
            control: <span className="st-fixed">{sheet.email || 'None on file'}</span>,
          },
          {
            id: 'since',
            label: 'Member since',
            hint: 'When you joined.',
            control: <span className="st-fixed">{joined(sheet.created_at)}</span>,
          },
        ],
      },
      {
        id: 'appearance',
        label: 'Appearance',
        group: 'Personalization',
        items: [
          {
            id: 'theme',
            label: 'Theme',
            hint: 'Applies everywhere, immediately.',
            control: (
              <div className="st-themes" role="group" aria-label="Theme">
                {THEMES.map((entry) => (
                  <ThemeCard
                    key={entry.skin || entry.base}
                    label={entry.label}
                    hint={entry.hint}
                    /* Light and dark are previewed by their base, the four
                       skins by their own name. */
                    preview={entry.skin || entry.base}
                    /* A skin is on when it is the stored one. Light and dark
                       are on when there is no skin and the resolved colour
                       matches — `theme_mode` is not enough on its own, because
                       'system' resolves to one of them and the card that is
                       actually painting the screen is the one to mark. */
                    on={
                      entry.skin
                        ? prefs.theme_skin === entry.skin
                        : !prefs.theme_skin && theme === entry.base
                    }
                    busy={busy}
                    onPick={() => pickTheme(entry.skin, entry.base)}
                  />
                ))}
              </div>
            ),
          },
          {
            id: 'theme-system',
            label: 'Match my device',
            hint: 'Follows your system between light and dark. Turning it on clears a palette.',
            control: (
              <Toggle
                on={prefs.theme_mode === 'system' && !prefs.theme_skin}
                busy={busy}
                label="Match my device"
                onFlip={() =>
                  pickThemeMode(
                    prefs.theme_mode === 'system' && !prefs.theme_skin ? theme : 'system',
                  )
                }
              />
            ),
          },
          {
            id: 'accent',
            label: 'Accent color',
            hint: skinned
              ? `${skinLabel} brings its own colors. Switch to Light or Dark to choose one.`
              : 'The color AMC Guide uses for progress, links and highlights.',
            control: (
              /* Left on screen and switched off rather than removed. The row
                 disappearing when a palette is picked would read as the app
                 having lost the setting, and the reader would have no way to
                 find out that the palette is what took it — which is the one
                 thing the hint above now says. */
              <div
                className={`st-swatches${skinned ? ' is-locked' : ''}`}
                role="group"
                aria-label="Accent color"
              >
                {ACCENTS.map((accent) => (
                  <button
                    key={accent.key}
                    type="button"
                    className={`st-swatch${!skinned && prefs.accent === accent.key ? ' is-on' : ''}`}
                    style={{ '--swatch': accent.swatch } as React.CSSProperties}
                    aria-pressed={!skinned && prefs.accent === accent.key}
                    aria-label={accent.label}
                    title={skinned ? `${skinLabel} sets its own accent` : accent.label}
                    disabled={busy || skinned}
                    onClick={() => void savePref({ accent: accent.key }, 'Accent')}
                  />
                ))}
              </div>
            ),
          },
          {
            id: 'text-size',
            label: 'Problem text size',
            hint: 'The size of problem statements, answer choices and solutions.',
            wide: true,
            control: (
              <Segmented<ProblemTextSize>
                value={prefs.problem_text_size}
                options={[
                  { value: 'standard', label: 'Standard' },
                  { value: 'large', label: 'Large' },
                  { value: 'larger', label: 'Larger' },
                ]}
                busy={busy}
                label="Problem text size"
                onPick={(value) => void savePref({ problem_text_size: value }, 'Text size')}
              />
            ),
          },
          {
            id: 'motion',
            label: 'Reduce animations',
            hint: 'Turns off page transitions and bar animations across the app.',
            control: (
              <Toggle
                on={prefs.reduce_motion}
                busy={busy}
                label="Reduce animations"
                onFlip={() => void savePref({ reduce_motion: !prefs.reduce_motion }, 'Motion')}
              />
            ),
          },
          {
            id: 'ambient',
            label: 'Animated background',
            hint: 'The grid, the floating dots and the slow color shift behind every page.',
            control: (
              <Toggle
                on={prefs.show_ambient}
                busy={busy}
                label="Animated background"
                onFlip={() => void savePref({ show_ambient: !prefs.show_ambient }, 'Background')}
              />
            ),
          },
          {
            id: 'rail',
            label: 'Collapsed navigation',
            hint: 'Shrinks the left sidebar to icons. The button on it does the same thing.',
            control: (
              <Toggle
                on={prefs.nav_collapsed}
                busy={busy}
                label="Collapsed navigation"
                onFlip={() => void savePref({ nav_collapsed: !prefs.nav_collapsed }, 'Navigation')}
              />
            ),
          },
        ],
      },
      {
        id: 'solving',
        label: 'Solving problems',
        group: 'Personalization',
        note: 'How a problem page behaves while you work on it.',
        items: [
          {
            id: 'aime-choices',
            label: 'Answer choices on AIME problems',
            hint: 'Five choices to pick from on an AIME problem, as on the AMC. A timed AIME mock always '
              + 'has you type the answer, as the real one does.',
            control: (
              <Toggle
                on={prefs.aime_choices}
                busy={busy}
                label="Answer choices on AIME problems"
                onFlip={() => void savePref({ aime_choices: !prefs.aime_choices }, 'AIME answer choices')}
              />
            ),
          },
          {
            id: 'technique-in',
            label: 'Show the technique at the top',
            hint: 'Where the technique a problem needs is named above it before you answer. It names the '
              + 'way in, so it makes a problem easier. It is in the problem’s details either way.',
            wide: true,
            control: (
              <div className="st-plan-chips" role="group" aria-label="Show the technique at the top">
                {TECHNIQUE_PLACE_LABELS.map(({ value, label }) => {
                  const on = prefs.technique_in.includes(value);
                  return (
                    <button key={value} type="button" className={`st-pick${on ? ' is-on' : ''}`} aria-pressed={on}
                            disabled={busy}
                            onClick={() => void savePref({
                              technique_in: on ? prefs.technique_in.filter((v) => v !== value) : [...prefs.technique_in, value],
                            }, 'Technique')}>
                      {label}
                    </button>
                  );
                })}
              </div>
            ),
          },
          {
            id: 'keyboard',
            label: 'Keyboard shortcuts',
            hint: 'A–E picks a choice, Enter checks it, → and ← go to the next and previous problem.',
            control: (
              <Toggle
                on={prefs.keyboard_shortcuts}
                busy={busy}
                label="Keyboard shortcuts"
                onFlip={() => void savePref({ keyboard_shortcuts: !prefs.keyboard_shortcuts }, 'Keyboard shortcuts')}
              />
            ),
          },
          {
            id: 'key-hints',
            label: 'Show the keys under each problem',
            hint: prefs.keyboard_shortcuts
              ? 'A short line naming the keys that work right now. The keys still work with it off.'
              : 'Turn keyboard shortcuts on to change this.',
            control: (
              <Toggle
                on={prefs.key_hints && prefs.keyboard_shortcuts}
                busy={busy}
                disabled={!prefs.keyboard_shortcuts}
                label="Show the keys under each problem"
                onFlip={() => void savePref({ key_hints: !prefs.key_hints }, 'Key hints')}
              />
            ),
          },
          {
            id: 'stopwatch',
            label: 'Show the stopwatch',
            hint: 'The time on a problem as you work. Your time is still recorded with it hidden, and a '
              + "timed set's clock always shows.",
            control: (
              <Toggle
                on={prefs.show_stopwatch}
                busy={busy}
                label="Show the stopwatch"
                onFlip={() => void savePref({ show_stopwatch: !prefs.show_stopwatch }, 'Stopwatch')}
              />
            ),
          },
          {
            id: 'confirm-reveal',
            label: 'Ask before showing a solution',
            hint: 'Show solution counts as a miss and brings the problem back for review, so it asks first.',
            control: (
              <Toggle
                on={prefs.confirm_reveal}
                busy={busy}
                label="Ask before showing a solution"
                onFlip={() => void savePref({ confirm_reveal: !prefs.confirm_reveal }, 'Solution check')}
              />
            ),
          },
          {
            id: 'solution-steps',
            label: 'How solutions open',
            hint: 'One step at a time lets you try the next step yourself before reading it.',
            wide: true,
            control: (
              <Segmented
                value={prefs.solution_steps}
                options={[{ value: 'all', label: 'All at once' }, { value: 'one', label: 'One step at a time' }] as const}
                busy={busy}
                label="How solutions open"
                onPick={(value) => void savePref({ solution_steps: value }, 'Solutions')}
              />
            ),
          },
          {
            id: 'blind',
            label: 'Blind practice',
            hint: 'Hides the topic, technique and rating until you answer, so you practise spotting what a '
              + 'problem needs. Mixed sets always do this.',
            control: (
              <Toggle
                on={prefs.blind_practice}
                busy={busy}
                label="Blind practice"
                onFlip={() => void savePref({ blind_practice: !prefs.blind_practice }, 'Blind practice')}
              />
            ),
          },
          {
            id: 'confidence',
            label: 'Ask how sure I am',
            hint: '"How sure are you?" after you pick an answer. It powers the confidence notes in Score Plan.',
            control: (
              <Toggle
                on={prefs.ask_confidence}
                busy={busy}
                label="Ask how sure I am"
                onFlip={() => void savePref({ ask_confidence: !prefs.ask_confidence }, 'Confidence question')}
              />
            ),
          },
          {
            id: 'miss-reason',
            label: 'Ask why I missed',
            hint: 'One tap under a wrong answer (careless, didn\'t know the idea, ran out of time…). '
              + 'It picks your next step, and your study plan trains what you say went wrong, so '
              + 'turning it off makes the plan less personal.',
            control: (
              <Toggle
                on={prefs.ask_miss_reason}
                busy={busy}
                label="Ask why I missed"
                onFlip={() => void savePref({ ask_miss_reason: !prefs.ask_miss_reason }, 'Miss question')}
              />
            ),
          },
          {
            id: 'tutor',
            label: 'Offer step-by-step help after a miss',
            hint: 'After a reveal, or a miss you put down to the idea, a small "Work through it" button '
              + 'appears. It never opens on its own. It walks the solution one step at a time, then '
              + 'gives you a similar problem to do alone.',
            control: (
              <Toggle
                on={prefs.tutor_offer}
                busy={busy}
                label="Offer step-by-step help after a miss"
                onFlip={() => void savePref({ tutor_offer: !prefs.tutor_offer }, 'Step-by-step help')}
              />
            ),
          },
        ],
      },
      {
        id: 'practice',
        label: 'Practice',
        group: 'Personalization',
        items: [
          {
            id: 'review-size',
            label: 'Review set size',
            hint: 'How many missed problems make one review set: what "Start a review set" deals and '
              + "what today's plan asks for. The rest wait for later sets.",
            wide: true,
            control: (
              <Segmented
                value={prefs.review_set_size}
                options={REVIEW_SET_SIZES.map((n) => ({ value: n, label: String(n) }))}
                busy={busy}
                label="Review set size"
                onPick={(value) => void savePref({ review_set_size: value }, 'Review set size')}
              />
            ),
          },
          {
            id: 'problems-sort',
            label: 'Problems list order',
            hint: 'How the Problems page is sorted when you open it. You can still change it there.',
            wide: true,
            control: (
              <Segmented<ProblemsSort>
                value={prefs.problems_sort}
                options={[
                  { value: 'source', label: 'Contest order' },
                  { value: 'difficulty', label: 'Easiest first' },
                  { value: 'hardest', label: 'Hardest first' },
                  { value: 'topic', label: 'By topic' },
                ]}
                busy={busy}
                label="Problems list order"
                onPick={(value) => void savePref({ problems_sort: value }, 'Problems order')}
              />
            ),
          },
          {
            id: 'set-rating',
            label: 'Show my rating during sets',
            hint: 'Your rating out of 12 at the top of each problem in a set. The dashboard and each '
              + "set's report still show it.",
            control: (
              <Toggle
                on={prefs.show_set_rating}
                busy={busy}
                label="Show my rating during sets"
                onFlip={() => void savePref({ show_set_rating: !prefs.show_set_rating }, 'Rating')}
              />
            ),
          },
        ],
      },
      {
        id: 'plan',
        label: 'Study plan',
        group: 'Personalization',
        note: 'Each change rebuilds your weeks from today. Days you ticked and sets you moved stay.',
        items: planRows,
      },
      {
        id: 'notifications',
        label: 'Notifications',
        group: 'Personalization',
        /* The switches backend/tracking/notify.py sweeps by: a topic that is off
           is not looked at, so it writes nothing while it is off. */
        note: 'What the bell tells you. A topic that is off is not checked at all, so it does not '
          + 'save up notifications for when you turn it back on.',
        items: [
          {
            id: 'notify-on',
            label: 'Notifications',
            hint: 'The bell in the top bar. Off hides it everywhere; nothing is deleted.',
            control: (
              <Toggle
                on={prefs.notifications_enabled}
                busy={busy}
                label="Notifications"
                onFlip={() => void savePref({ notifications_enabled: !prefs.notifications_enabled }, 'Notifications')}
              />
            ),
          },
          {
            id: 'notify-popups',
            label: 'Pop-ups',
            hint: 'A new notification also appears on screen for a moment, not only on the bell.',
            control: (
              <Toggle
                on={prefs.notify_popups}
                busy={busy}
                disabled={!prefs.notifications_enabled}
                label="Pop-ups"
                onFlip={() => void savePref({ notify_popups: !prefs.notify_popups }, 'Pop-ups')}
              />
            ),
          },
          ...([
            ['notify_plan', 'Study plan', "Today's plan, and the contest coming up: a month, two weeks, a week, "
              + 'three days and the day before.'],
            ['notify_review', 'Review', "When today's review set is waiting."],
            ['notify_mocks', 'Mock contests', "This week's mock still to sit, and a new best on a mock."],
            ['notify_streak', 'Streak milestones', 'Days in a row: 3, 7, 14, 30, 50, 100 and on from there.'],
          ] as const).map(([key, label, hint]) => ({
            id: key.replace('_', '-'),
            label,
            hint: prefs.notifications_enabled ? hint : `${hint} Turn notifications on to change this.`,
            control: (
              <Toggle
                on={prefs[key]}
                busy={busy}
                disabled={!prefs.notifications_enabled}
                label={label}
                onFlip={() => void savePref({ [key]: !prefs[key] }, label)}
              />
            ),
          })),
        ],
      },
      {
        id: 'data',
        label: 'Data & export',
        group: 'Data',
        items: [
          {
            id: 'export-json',
            label: 'Export everything',
            /* Every table the account owns (ACCOUNT_TABLES in backend/api/settings.py). */
            hint: 'All your data in one JSON file: every answer, your review log, mock scores, '
              + 'your study plan and your settings.',
            control: (
              <a
                className="st-btn"
                href={service.exportUrl('all', 'json')}
                download
              >
                Download JSON
              </a>
            ),
          },
          {
            // This said "On the machine running AMC Guide. Nothing is uploaded
            // anywhere." / "This device", which was true of a laptop and is a
            // false statement on a hosted install — everything here is in the
            // server's database, which is a different promise and a weaker
            // one. It is the same claim the privacy policy used to make; both
            // were written when the only machine was the author's.
            id: 'storage',
            label: 'Where your data lives',
            hint:
              "It's stored on the server running AMC Guide. It's never sold or shared. The Privacy Policy "
        + "has the details.",
            control: <span className="st-fixed">This server</span>,
          },
        ],
      },
      {
        id: 'about',
        label: 'About',
        group: 'System',
        items: [
          {
            id: 'version',
            label: 'Version',
            hint: "The build you're running.",
            control: <span className="st-fixed">AMC Guide 1.2.0</span>,
          },
          {
            id: 'legal',
            label: 'Terms and privacy',
            hint: 'How your data is used.',
            /* The routes are the long spellings. /terms, /privacy and /about
               are not routed at all, so all three of these used to fall through
               to the catch-all and land on the home page. See App.tsx. */
            control: (
              <div className="st-links">
                <Link className="st-btn is-small" to="/terms-of-service">Terms</Link>
                <Link className="st-btn is-small" to="/privacy-policy">Privacy</Link>
                <Link className="st-btn is-small" to="/cookie-policy">Cookies</Link>
                <Link className="st-btn is-small" to="/your-data">Your data</Link>
                <Link className="st-btn is-small" to="/about-us">About</Link>
              </div>
            ),
          },
        ],
      },
      {
        id: 'danger',
        label: 'Reset and delete',
        group: 'Danger zone',
        note:
          "Each one asks first and tells you what it removes. None can be undone and there's no "
          + 'backup, so export your data first.',
        items: ASKS.map((entry) => ({
          id: entry.scope,
          label: entry.label,
          hint: entry.hint,
          danger: true,
          control: (
            <button
              type="button"
              className="st-btn is-danger"
              disabled={busy}
              onClick={() => {
                setAskFailure(null);
                setAsk(entry);
              }}
            >
              {entry.action}
            </button>
          ),
        })),
      },
    ];
  }, [
    busy,
    name,
    pickTheme,
    planRows,
    pickThemeMode,
    prefs,
    savePref,
    saveSheet,
    sheet,
    skinLabel,
    skinned,
    theme,
  ]);

  const current = useMemo(
    () => sections.find((entry) => entry.id === routeSection) ?? sections[0] ?? null,
    [routeSection, sections],
  );

  /* With a search running the nav stops being the thing that chooses what is
     shown: every section is drawn, filtered to its matching rows, and the ones
     with nothing left drop out. */
  const term = query.trim().toLowerCase();
  const results = useMemo(() => {
    if (!term) return null;
    return sections
      .map((entry) => ({
        ...entry,
        items: entry.items.filter((item) =>
          `${item.label} ${item.hint} ${entry.label}`.toLowerCase().includes(term),
        ),
      }))
      .filter((entry) => entry.items.length > 0);
  }, [sections, term]);

  const groups = useMemo(() => {
    const out: { group: string; entries: Section[] }[] = [];
    sections.forEach((entry) => {
      const found = out.find((row) => row.group === entry.group);
      if (found) found.entries.push(entry);
      else out.push({ group: entry.group, entries: [entry] });
    });
    return out;
  }, [sections]);

  /* The arrival cascade. Bound to the read rather than to mount, so it
     starts when there is something to animate — see hooks/usePageEntrance. */
  const entering = usePageEntrance(!loading);

  if (loading) return <Loading label="Loading your settings" />;
  if (error && !sheet) return <ErrorState message={error} onRetry={reload} />;
  if (!sheet) return <ErrorState message="Couldn't load your settings. Try refreshing." onRetry={reload} />;

  const shown = results ?? (current ? [current] : []);

  return (
    <div className="st-page">
      <div className={`st-shell page-shell${entering ? ' pg-enter' : ''}`}>
        {/* The whole window, with no rail or top bar (App.tsx, `no-chrome`):
            the arrow in the corner is the way out, back to the page the reader
            came from. */}
        <header className="st-head">
          <Link className="st-exit" to={settingsExit()} aria-label="Leave settings" title="Back">
            <ArrowLeft aria-hidden="true" />
          </Link>
          <div className="st-head-text">
            <h1>Settings</h1>
            <p className="st-quiet">Your preferences</p>
          </div>
          <span className={`st-status${saved || failure ? ' is-on' : ''}`} role="status">
            {failure ? <em className="st-bad">{failure}</em> : (saved ?? '')}
          </span>
          <button type="button" className="st-signout" onClick={() => void signOut().then(() => navigate('/home', { replace: true }))}>
            Sign out
          </button>
        </header>

        <div className="st-body">
          <nav className="st-nav" aria-label="Settings sections">
            <input
              className="st-search"
              type="search"
              placeholder="Search settings…"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              aria-label="Search settings"
            />
            {groups.map((row) => (
              <div className="st-nav-group" key={row.group}>
                <h2>{row.group}</h2>
                {row.entries.map((entry) => (
                  <button
                    key={entry.id}
                    type="button"
                    className={`st-nav-link${
                      !term && current?.id === entry.id ? ' is-on' : ''
                    }`}
                    onClick={() => {
                      setQuery('');
                      navigate(`/settings/${entry.id}`);
                    }}
                  >
                    {entry.label}
                  </button>
                ))}
              </div>
            ))}
          </nav>

          <div className="st-content">
            {term && shown.length === 0 && (
              <p className="st-empty">Nothing here matches "{query.trim()}".</p>
            )}

            {shown.map((entry) => {
              const plain = entry.items.filter((item) => !item.danger);
              const risky = entry.items.filter((item) => item.danger);
              return (
                <section className="st-card" key={entry.id}>
                  <h2>{entry.label}</h2>
                  {entry.note && <p className="st-note">{entry.note}</p>}
                  {plain.map((item) => (
                    <div className={`st-row${item.wide ? ' is-wide' : ''}`} key={item.id}>
                      <div className="st-row-text">
                        <span className="st-label">{item.label}</span>
                        <span className="st-quiet">{item.hint}</span>
                      </div>
                      <div className="st-row-control">{item.control}</div>
                    </div>
                  ))}
                  {risky.length > 0 && (
                    <div className="st-risky">
                      {risky.map((item) => (
                        <div className="st-row" key={item.id}>
                          <div className="st-row-text">
                            <span className="st-label">{item.label}</span>
                            <span className="st-quiet">{item.hint}</span>
                          </div>
                          <div className="st-row-control">{item.control}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              );
            })}
          </div>
        </div>
      </div>

      {/* Over the page rather than in the row, because each differs in what
          it leaves behind and a row has one line to say it in. */}
      {ask && sheet && (
        <Confirm
          ask={ask}
          username={sheet.username}
          busy={asking}
          failure={askFailure}
          onClose={() => {
            if (asking) return;
            setAsk(null);
            setAskFailure(null);
          }}
          onGo={(typed) => void runAsk(ask.scope, typed)}
        />
      )}
    </div>
  );
}
