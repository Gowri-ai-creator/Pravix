/**
 * VoiceNumberConfirm — Spoken number confirmation component.
 *
 * Used for clinical vitals (temperature, pulse, SpO2, BP) where STT
 * misrecognition of similar-sounding numbers (90 vs 19, 98 vs 89) could
 * cause incorrect triage classification.
 *
 * Flow:
 *   1. Displays & speaks "You said {value}, is that correct?"
 *   2. Listens for yes/no voice response
 *   3. On confirm → calls onConfirm(value)
 *   4. On reject  → calls onReject() to re-capture
 *   5. After 3 failed confirmations → shows manual input fallback
 *      that writes to the SAME state variable as voice capture
 *
 * Design constraint: manual fallback writes to the SAME React state variable
 * used by voice capture. No separate state.
 */
import React, { useState, useEffect, useCallback, useRef } from 'react';
import useVoiceCapture from '../hooks/useVoiceCapture';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';

// Yes/no word sets across supported languages
const YES_WORDS = new Set([
  'yes', 'yeah', 'yep', 'correct', 'right', 'ok', 'okay',
  'ஆமாம்', 'ஆம்', 'ஆமா', 'சரி', 'சரியா',
  'हाँ', 'हां', 'जी', 'जी हां', 'सही',
]);

const NO_WORDS = new Set([
  'no', 'nope', 'wrong', 'incorrect',
  'இல்ல', 'இல்லை', 'வேண்டாம்', 'தவறு',
  'नहीं', 'ना', 'गलत',
]);

const LABELS = {
  ta: {
    confirmPrompt: (v) => `நீங்க சொன்னது ${v}, சரியா? ஆமாம் அல்லது இல்லை என்று சொல்லுங்கள்.`,
    listening: 'கேட்கிறது... ஆமாம் / இல்லை சொல்லுங்கள்',
    notUnderstood: 'புரியவில்லை. மீண்டும் ஆமாம் அல்லது இல்லை சொல்லுங்கள்.',
    manualFallback: 'குரல் மூலம் உறுதிப்படுத்த இயலவில்லை. கீழே தட்டச்சு செய்யவும்:',
    manualPlaceholder: 'சரியான மதிப்பை உள்ளிடுங்கள்',
    manualSubmit: 'உறுதிப்படுத்துக ✓',
    yesLabel: '✅ ஆமாம்',
    noLabel: '❌ இல்லை',
  },
  en: {
    confirmPrompt: (v) => `You said ${v}. Is that correct? Say yes or no.`,
    listening: 'Listening... Say yes or no',
    notUnderstood: 'Not understood. Please say yes or no.',
    manualFallback: 'Voice confirmation failed. Please type the correct value:',
    manualPlaceholder: 'Enter correct value',
    manualSubmit: 'Confirm ✓',
    yesLabel: '✅ Yes',
    noLabel: '❌ No',
  },
  hi: {
    confirmPrompt: (v) => `आपने कहा ${v}, क्या यह सही है? हाँ या नहीं बोलें।`,
    listening: 'सुन रहा हूँ... हाँ या नहीं बोलें',
    notUnderstood: 'समझ नहीं आया। कृपया हाँ या नहीं बोलें।',
    manualFallback: 'वॉयस पुष्टि विफल। कृपया सही मान टाइप करें:',
    manualPlaceholder: 'सही मान दर्ज करें',
    manualSubmit: 'पुष्टि करें ✓',
    yesLabel: '✅ हाँ',
    noLabel: '❌ नहीं',
  },
};

const MAX_VOICE_ATTEMPTS = 3;

export default function VoiceNumberConfirm({
  value,
  language = 'ta',
  onConfirm,
  onReject,
  onManualOverride, // writes to the SAME state as voice — (newValue) => setFieldState(newValue)
  fieldLabel = '',
}) {
  const [attempts, setAttempts] = useState(0);
  const [showManual, setShowManual] = useState(false);
  const [manualValue, setManualValue] = useState(String(value ?? ''));
  const [statusMsg, setStatusMsg] = useState('');
  const hasListenedRef = useRef(false);

  const l = LABELS[language] || LABELS.ta;
  const confirmText = l.confirmPrompt(value);

  // Speak the confirmation prompt
  const { speak } = useVoiceAnnounce({ text: '', language, enabled: false });

  // STT for yes/no capture
  const voice = useVoiceCapture({ language, mode: 'text' });

  // Speak the confirmation on mount
  useEffect(() => {
    if (value != null) {
      speak(confirmText, language);
    }
  }, [value]);

  // Process yes/no transcript
  useEffect(() => {
    if (!voice.transcript || hasListenedRef.current) return;

    const spoken = voice.transcript.trim().toLowerCase();
    const words = spoken.split(/\s+/);

    const isYes = words.some(w => YES_WORDS.has(w));
    const isNo = words.some(w => NO_WORDS.has(w));

    if (isYes && !isNo) {
      hasListenedRef.current = true;
      onConfirm(value);
    } else if (isNo && !isYes) {
      hasListenedRef.current = true;
      const newAttempts = attempts + 1;
      setAttempts(newAttempts);
      if (newAttempts >= MAX_VOICE_ATTEMPTS) {
        setShowManual(true);
        setStatusMsg(l.manualFallback);
      } else {
        onReject();
      }
    } else {
      // Didn't understand
      setStatusMsg(l.notUnderstood);
      const newAttempts = attempts + 1;
      setAttempts(newAttempts);
      if (newAttempts >= MAX_VOICE_ATTEMPTS) {
        setShowManual(true);
        setStatusMsg(l.manualFallback);
      }
    }
  }, [voice.transcript]);

  // Auto-start listening after the speak finishes (small delay)
  useEffect(() => {
    if (value == null) return;
    const timer = setTimeout(() => {
      if (!showManual) {
        hasListenedRef.current = false;
        voice.start();
      }
    }, 2500); // wait for TTS to play
    return () => clearTimeout(timer);
  }, [value, attempts]);

  const handleManualSubmit = (e) => {
    e.preventDefault();
    const parsed = parseFloat(manualValue);
    if (!isNaN(parsed) && isFinite(parsed)) {
      // Write to the SAME state as voice capture
      onManualOverride(parsed);
      onConfirm(parsed);
    }
  };

  const handleTapYes = () => {
    voice.stop();
    onConfirm(value);
  };

  const handleTapNo = () => {
    voice.stop();
    const newAttempts = attempts + 1;
    setAttempts(newAttempts);
    if (newAttempts >= MAX_VOICE_ATTEMPTS) {
      setShowManual(true);
      setStatusMsg(l.manualFallback);
    } else {
      onReject();
    }
  };

  return (
    <div className="bg-amber-50 border-2 border-amber-300 rounded-xl p-4 my-3 animate-pulse-slow">
      {/* Confirmation prompt */}
      <div className="flex items-center space-x-2 mb-3">
        <span className="text-2xl">🔊</span>
        <p className="text-base font-bold text-amber-900">
          {fieldLabel && <span className="text-amber-700 text-sm block">{fieldLabel}</span>}
          {confirmText}
        </p>
      </div>

      {/* Status message */}
      {statusMsg && (
        <p className="text-sm font-semibold text-amber-700 mb-3 animate-pulse">
          {statusMsg}
        </p>
      )}

      {!showManual ? (
        <>
          {/* Voice listening indicator */}
          {voice.isListening && (
            <div className="text-sm font-bold text-tngov-green animate-pulse mb-3">
              🎙️ {l.listening}
            </div>
          )}

          {/* Tap fallback buttons for yes/no (always visible) */}
          <div className="flex space-x-3">
            <button
              type="button"
              onClick={handleTapYes}
              className="flex-1 py-3 bg-tngov-green hover:bg-green-700 text-white font-bold rounded-lg text-sm transition-all"
            >
              {l.yesLabel}
            </button>
            <button
              type="button"
              onClick={handleTapNo}
              className="flex-1 py-3 bg-tngov-red hover:bg-red-700 text-white font-bold rounded-lg text-sm transition-all"
            >
              {l.noLabel}
            </button>
          </div>
        </>
      ) : (
        /* Manual fallback after 3 failed voice attempts — writes to SAME state */
        <form onSubmit={handleManualSubmit} className="space-y-3">
          <input
            type="number"
            step="any"
            value={manualValue}
            onChange={(e) => setManualValue(e.target.value)}
            placeholder={l.manualPlaceholder}
            className="w-full px-4 py-3 rounded-lg border-2 border-amber-400 focus:border-tngov-blue text-xl font-bold text-center bg-white"
            autoFocus
          />
          <button
            type="submit"
            className="w-full py-3 bg-tngov-green hover:bg-green-700 text-white font-extrabold rounded-lg transition-all"
          >
            {l.manualSubmit}
          </button>
        </form>
      )}
    </div>
  );
}
