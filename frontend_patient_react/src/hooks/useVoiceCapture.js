/**
 * useVoiceCapture — Reusable STT hook wrapping the Web Speech API.
 *
 * Supports two modes:
 *   "text"   — returns raw transcript string
 *   "number" — parses spoken numbers (English, Tamil, Hindi number words)
 *              into a numeric value; returns null on parse failure.
 *
 * Design rule: the caller's React state is the single source of truth.
 * Voice capture writes to the same state variable as manual input — no
 * separate voiceValue / manualValue split.
 */
import { useState, useRef, useCallback, useEffect } from 'react';

// --- Spoken-word → number lookup tables ---

const ENGLISH_NUMBERS = {
  zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7,
  eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13,
  fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18,
  nineteen: 19, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60,
  seventy: 70, eighty: 80, ninety: 90, hundred: 100, thousand: 1000,
};

const TAMIL_NUMBERS = {
  'பூஜ்ஜியம்': 0, 'ஒன்று': 1, 'இரண்டு': 2, 'மூன்று': 3, 'நான்கு': 4,
  'ஐந்து': 5, 'ஆறு': 6, 'ஏழு': 7, 'எட்டு': 8, 'ஒன்பது': 9,
  'பத்து': 10, 'பதினொன்று': 11, 'பன்னிரண்டு': 12, 'பதின்மூன்று': 13,
  'பதினான்கு': 14, 'பதினைந்து': 15, 'பதினாறு': 16, 'பதினேழு': 17,
  'பதினெட்டு': 18, 'பத்தொன்பது': 19, 'இருபது': 20, 'முப்பது': 30,
  'நாற்பது': 40, 'ஐம்பது': 50, 'அறுபது': 60, 'எழுபது': 70,
  'எண்பது': 80, 'தொண்ணூறு': 90, 'நூறு': 100,
  // Combined forms (common speech)
  'இருபத்தி': 20, 'முப்பத்தி': 30, 'நாற்பத்தி': 40, 'ஐம்பத்தி': 50,
  'அறுபத்தி': 60, 'எழுபத்தி': 70, 'எண்பத்தி': 80, 'தொண்ணூற்று': 90,
  'தொண்ணூற்றி': 90, 'நூற்று': 100, 'நூற்றி': 100,
};

const HINDI_NUMBERS = {
  'शून्य': 0, 'एक': 1, 'दो': 2, 'तीन': 3, 'चार': 4, 'पांच': 5,
  'पाँच': 5, 'छह': 6, 'छे': 6, 'सात': 7, 'आठ': 8, 'नौ': 9,
  'दस': 10, 'ग्यारह': 11, 'बारह': 12, 'तेरह': 13, 'चौदह': 14,
  'पंद्रह': 15, 'सोलह': 16, 'सत्रह': 17, 'अठारह': 18, 'उन्नीस': 19,
  'बीस': 20, 'तीस': 30, 'चालीस': 40, 'पचास': 50, 'साठ': 60,
  'सत्तर': 70, 'अस्सी': 80, 'नब्बे': 90, 'सौ': 100,
};

// Decimal point words across languages
const POINT_WORDS = new Set([
  'point', 'dot', 'decimal',
  'புள்ளி',           // Tamil
  'दशमलव', 'पॉइंट',    // Hindi
]);

/**
 * Attempt to parse a spoken transcript into a number.
 * Handles: raw digits ("98.6"), English words ("ninety eight point six"),
 * Tamil words ("தொண்ணூற்று எட்டு புள்ளி ஆறு"), Hindi words, and mixes.
 *
 * Returns the parsed number, or null if unparsable.
 */
function parseSpokenNumber(raw) {
  if (!raw || !raw.trim()) return null;

  const cleaned = raw.trim();

  // Fast path: already a plain number
  const direct = parseFloat(cleaned);
  if (!isNaN(direct) && isFinite(direct)) return direct;

  // Tokenize
  const tokens = cleaned.toLowerCase().replace(/,/g, '').split(/[\s\-]+/);

  let integerPart = 0;
  let decimalPart = '';
  let inDecimal = false;
  let foundAny = false;

  const ALL_WORDS = { ...ENGLISH_NUMBERS, ...TAMIL_NUMBERS, ...HINDI_NUMBERS };

  for (const tok of tokens) {
    // Check for decimal point word
    if (POINT_WORDS.has(tok)) {
      inDecimal = true;
      continue;
    }

    // Check for a plain digit token
    const digitVal = parseFloat(tok);
    if (!isNaN(digitVal) && isFinite(digitVal)) {
      if (inDecimal) {
        decimalPart += tok;
      } else {
        integerPart += digitVal;
      }
      foundAny = true;
      continue;
    }

    // Check word lookup
    if (tok in ALL_WORDS) {
      const val = ALL_WORDS[tok];
      if (inDecimal) {
        decimalPart += String(val);
      } else {
        // Handle "hundred" / "நூறு" as multiplier
        if (val === 100 && integerPart > 0) {
          integerPart *= 100;
        } else if (val === 1000 && integerPart > 0) {
          integerPart *= 1000;
        } else {
          integerPart += val;
        }
      }
      foundAny = true;
      continue;
    }

    // Unknown token — keep going (STT may add filler words)
  }

  if (!foundAny) return null;

  const result = decimalPart
    ? parseFloat(`${integerPart}.${decimalPart}`)
    : integerPart;

  return isNaN(result) ? null : result;
}

/**
 * @param {object} options
 * @param {string} options.language — 'ta' | 'hi' | 'en'
 * @param {'text'|'number'} options.mode — parsing mode
 */
export default function useVoiceCapture({ language = 'ta', mode = 'text' } = {}) {
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [parsedNumber, setParsedNumber] = useState(null);
  const [error, setError] = useState('');
  const recognitionRef = useRef(null);

  // Map language codes
  const langMap = { ta: 'ta-IN', hi: 'hi-IN', en: 'en-IN' };

  // Tear down on unmount
  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try { recognitionRef.current.abort(); } catch (_) { /* noop */ }
      }
    };
  }, []);

  const start = useCallback(() => {
    setError('');
    setTranscript('');
    setParsedNumber(null);

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError('Speech recognition not supported in this browser.');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = langMap[language] || 'en-IN';

    recognition.onstart = () => setIsListening(true);

    recognition.onresult = (event) => {
      const spoken = event.results[0][0].transcript;
      setTranscript(spoken);

      if (mode === 'number') {
        const num = parseSpokenNumber(spoken);
        setParsedNumber(num); // null if parse failed
      }
    };

    recognition.onerror = (event) => {
      console.warn('[useVoiceCapture] error:', event.error);
      setError(event.error === 'no-speech'
        ? (language === 'ta' ? 'குரல் கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும்.' : 'No speech detected. Please try again.')
        : `Voice error: ${event.error}`);
      setIsListening(false);
    };

    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch (e) {
      // If already running, restart
      recognition.stop();
      setTimeout(() => recognition.start(), 100);
    }
  }, [language, mode]);

  const stop = useCallback(() => {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch (_) { /* noop */ }
    }
    setIsListening(false);
  }, []);

  return {
    isListening,
    transcript,       // raw spoken text (always available)
    parsedNumber,     // only meaningful in mode:"number"; null = parse failed
    start,
    stop,
    error,
  };
}

// Exported for direct use by VoiceNumberConfirm and other components
export { parseSpokenNumber };
