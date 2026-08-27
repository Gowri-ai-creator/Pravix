import React, { useState, useEffect, useRef } from 'react';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';
import useVoiceCapture from '../hooks/useVoiceCapture';

/**
 * Voice-driven consent screen.
 *
 * Bug Fix 3: Records individual consent types using the real backend ConsentType
 * enum values (data_collection, voice_processing, telemedicine, record_storage)
 * instead of the invalid "general_triage".
 *
 * Voice flow: speaks each consent clause aloud, asks "do you agree?",
 * captures yes/no voice response. Manual checkboxes remain as fallback.
 * Voice and checkboxes write to the SAME state variables.
 */

// Yes/no word sets (reused from VoiceNumberConfirm pattern)
const YES_WORDS = new Set([
  'yes', 'yeah', 'yep', 'correct', 'right', 'ok', 'okay',
  'ஆமாம்', 'ஆம்', 'ஆமா', 'சரி',
  'हाँ', 'हां', 'जी', 'जी हां', 'सही',
]);

const NO_WORDS = new Set([
  'no', 'nope', 'wrong', 'incorrect',
  'இல்ல', 'இல்லை', 'வேண்டாம்',
  'नहीं', 'ना', 'गलत',
]);

// Consent clauses mapped to backend enum values
const CONSENT_CLAUSES = [
  { id: 'clause1', enumTypes: ['voice_processing', 'data_collection'] },
  { id: 'clause2', enumTypes: ['record_storage'] },
  { id: 'clause3', enumTypes: ['telemedicine'] },
];

export default function ConsentScreen({ language, patient, onNext }) {
  // These are the SAME state variables that both voice and checkbox write to
  const [voiceProcessing, setVoiceProcessing] = useState(true);
  const [dataSharing, setDataSharing] = useState(true);
  const [aiAnalysis, setAiAnalysis] = useState(true);
  const [loading, setLoading] = useState(false);

  // Voice flow state
  const [voiceActive, setVoiceActive] = useState(true);
  const [currentClause, setCurrentClause] = useState(0);
  const [voiceFlowDone, setVoiceFlowDone] = useState(false);
  const clauseProcessedRef = useRef(false);

  const { speak } = useVoiceAnnounce({ language, enabled: false });
  const voice = useVoiceCapture({ language, mode: 'text' });

  const textMap = {
    ta: {
      title: "சுகாதாரத் தரவு மற்றும் குரல் பதிவு சம்மதம்",
      sub: "தமிழ்நாடு அரசு சுகாதாரத் துறை தரவு பாதுகாப்பு வழிகாட்டுதல்கள்",
      c1Title: "1. குரல் பதிவு மற்றும் AI பகுப்பாய்வு",
      c1Desc: "அறிகுறிகளை எளிதாகக் கூற குரல் பதிவு செய்ய சம்மதிக்கிறேன்.",
      c2Title: "2. மருத்துவமனை தரவு சேமிப்பு",
      c2Desc: "எனது மருத்துவ விவரங்களை அரசு ஆரம்ப சுகாதார மைய பதிவேட்டில் சேமிக்க ஒப்புக்கொள்கிறேன்.",
      c3Title: "3. டெலிமெடிசின் ஆலோசனை",
      c3Desc: "தேவைப்படும் பட்சத்தில் அரசு மருத்துவருடன் காணொளி ஆலோசனை பெற சம்மதிக்கிறேன்.",
      acceptBtn: "ஒப்புக் கொள்கிறேன் (Accept & Proceed) ➔",
      askConsent: "ஒப்புக்கொள்கிறீர்களா? ஆமாம் அல்லது இல்லை என்று சொல்லுங்கள்.",
      cannotProceed: "இந்த சம்மதம் இல்லாமல் தொடர முடியாது.",
      voiceStatus: "🎙️ குரல் வழி சம்மதம் செயலில்",
    },
    en: {
      title: "Health Data & Voice Intake Consent",
      sub: "Government of Tamil Nadu Health Privacy Guidelines",
      c1Title: "1. Voice Recording & Speech AI Analysis",
      c1Desc: "I consent to using voice-first recording for symptom collection.",
      c2Title: "2. Electronic Health Record Storage",
      c2Desc: "I authorize storing my triage record in the Primary Health Centre portal.",
      c3Title: "3. Telemedicine Consultation",
      c3Desc: "I consent to remote consultation with duty doctors when required.",
      acceptBtn: "I Consent & Agree ➔",
      askConsent: "Do you agree? Say yes or no.",
      cannotProceed: "You cannot proceed without this consent.",
      voiceStatus: "🎙️ Voice consent active",
    },
    hi: {
      title: "स्वास्थ्य डेटा और वॉयस सहमति",
      sub: "तमिलनाडु सरकार स्वास्थ्य गोपनीयता दिशानिर्देश",
      c1Title: "1. वॉयस रिकॉर्डिंग और एआई विश्लेषण",
      c1Desc: "मैं लक्षण संग्रह के लिए वॉयस रिकॉर्डिंग की सहमति देता हूं।",
      c2Title: "2. इलेक्ट्रॉनिक स्वास्थ्य रिकॉर्ड",
      c2Desc: "मैं अपने डेटा को प्राथमिक स्वास्थ्य केंद्र पोर्टल में सहेजने की अनुमति देता हूं।",
      c3Title: "3. टेलीमेडिसिन परामर्श",
      c3Desc: "मैं डॉक्टर परामर्श के लिए सहमति देता हूं।",
      acceptBtn: "सहमति दें और आगे बढ़ें ➔",
      askConsent: "क्या आप सहमत हैं? हाँ या नहीं बोलें।",
      cannotProceed: "इस सहमति के बिना आगे नहीं बढ़ सकते।",
      voiceStatus: "🎙️ वॉयस सहमति सक्रिय",
    }
  };

  const t = textMap[language] || textMap.ta;

  // Clause descriptions for reading aloud
  const clauseTexts = [
    `${t.c1Title}. ${t.c1Desc}`,
    `${t.c2Title}. ${t.c2Desc}`,
    `${t.c3Title}. ${t.c3Desc}`,
  ];

  // Voice flow: speak each clause and ask for consent
  useEffect(() => {
    if (!voiceActive || voiceFlowDone || currentClause >= clauseTexts.length) return;

    clauseProcessedRef.current = false;

    // Speak the clause text, then ask for consent
    const speakClause = async () => {
      await speak(clauseTexts[currentClause], language);
      // Small delay, then ask consent
      setTimeout(async () => {
        await speak(t.askConsent, language);
        // Start listening
        setTimeout(() => voice.start(), 1500);
      }, 3000);
    };

    speakClause();
  }, [currentClause, voiceActive, voiceFlowDone]);

  // Process voice yes/no response for consent
  useEffect(() => {
    if (!voice.transcript || clauseProcessedRef.current) return;

    const spoken = voice.transcript.trim().toLowerCase();
    const words = spoken.split(/\s+/);
    const isYes = words.some(w => YES_WORDS.has(w));
    const isNo = words.some(w => NO_WORDS.has(w));

    if (!isYes && !isNo) return; // didn't understand

    clauseProcessedRef.current = true;

    // Map voice response to the same checkbox state
    const setters = [setVoiceProcessing, setDataSharing, setAiAnalysis];

    if (isYes) {
      setters[currentClause](true);
      // Move to next clause
      if (currentClause < clauseTexts.length - 1) {
        setCurrentClause(prev => prev + 1);
      } else {
        setVoiceFlowDone(true);
      }
    } else if (isNo) {
      setters[currentClause](false);
      // Required clause denied — warn but let them proceed to next
      if (currentClause === 0) {
        // Voice processing is required
        speak(t.cannotProceed, language);
        // Re-ask after warning
        setTimeout(() => {
          clauseProcessedRef.current = false;
          voice.start();
        }, 4000);
      } else {
        // Optional clauses — move forward
        if (currentClause < clauseTexts.length - 1) {
          setCurrentClause(prev => prev + 1);
        } else {
          setVoiceFlowDone(true);
        }
      }
    }
  }, [voice.transcript]);

  /**
   * Bug Fix 3: Submit individual consent records with REAL enum values.
   *
   * Mapping:
   *   Checkbox 1 (voiceProcessing) → voice_processing + data_collection
   *   Checkbox 2 (dataSharing)     → record_storage
   *   Checkbox 3 (aiAnalysis)      → telemedicine
   */
  const handleSubmit = async () => {
    if (!patient?.id) {
      onNext();
      return;
    }

    setLoading(true);
    try {
      // Build list of consent records to create
      const consents = [];

      if (voiceProcessing) {
        consents.push({ consent_type: 'voice_processing', granted: true });
        consents.push({ consent_type: 'data_collection', granted: true });
      }
      if (dataSharing) {
        consents.push({ consent_type: 'record_storage', granted: true });
      }
      if (aiAnalysis) {
        consents.push({ consent_type: 'telemedicine', granted: true });
      }

      // Post each consent individually (backend expects one per call)
      for (const consent of consents) {
        await fetch(`/patients/${patient.id}/consent`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(consent)
        });
      }
    } catch (e) {
      console.warn("Consent API notice:", e);
    } finally {
      setLoading(false);
      onNext();
    }
  };

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8">
        <div className="flex items-center space-x-3 mb-4">
          <span className="text-3xl">📋</span>
          <div>
            <h2 className="text-2xl font-extrabold text-tngov-darkblue">{t.title}</h2>
            <p className="text-xs text-slate-500 font-semibold">{t.sub}</p>
          </div>
        </div>

        {/* Voice status indicator */}
        {voiceActive && !voiceFlowDone && (
          <div className="mb-4 p-3 bg-tngov-lightgreen border border-tngov-green rounded-xl flex items-center space-x-2">
            <span className="text-xl animate-pulse">🎙️</span>
            <span className="text-sm font-bold text-tngov-green">{t.voiceStatus}</span>
            {voice.isListening && (
              <span className="text-xs font-semibold text-green-700 animate-pulse ml-auto">
                {language === 'ta' ? 'கேட்கிறது...' : 'Listening...'}
              </span>
            )}
          </div>
        )}

        <div className="space-y-4 mb-8 bg-slate-50 p-4 rounded-xl border border-slate-200">
          {/* Clause 1: Voice processing + data collection */}
          <label className={`flex items-start space-x-3 p-3 bg-white rounded-lg border-2 cursor-pointer transition-all ${
            currentClause === 0 && voiceActive && !voiceFlowDone ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
          }`}>
            <input
              type="checkbox"
              checked={voiceProcessing}
              onChange={(e) => setVoiceProcessing(e.target.checked)}
              className="w-6 h-6 text-tngov-green rounded border-slate-300 focus:ring-tngov-green mt-0.5"
            />
            <div>
              <h4 className="font-bold text-tngov-darkblue text-base">{t.c1Title}</h4>
              <p className="text-xs text-slate-600 font-medium">{t.c1Desc}</p>
            </div>
          </label>

          {/* Clause 2: Record storage */}
          <label className={`flex items-start space-x-3 p-3 bg-white rounded-lg border-2 cursor-pointer transition-all ${
            currentClause === 1 && voiceActive && !voiceFlowDone ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
          }`}>
            <input
              type="checkbox"
              checked={dataSharing}
              onChange={(e) => setDataSharing(e.target.checked)}
              className="w-6 h-6 text-tngov-green rounded border-slate-300 focus:ring-tngov-green mt-0.5"
            />
            <div>
              <h4 className="font-bold text-tngov-darkblue text-base">{t.c2Title}</h4>
              <p className="text-xs text-slate-600 font-medium">{t.c2Desc}</p>
            </div>
          </label>

          {/* Clause 3: Telemedicine */}
          <label className={`flex items-start space-x-3 p-3 bg-white rounded-lg border-2 cursor-pointer transition-all ${
            currentClause === 2 && voiceActive && !voiceFlowDone ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
          }`}>
            <input
              type="checkbox"
              checked={aiAnalysis}
              onChange={(e) => setAiAnalysis(e.target.checked)}
              className="w-6 h-6 text-tngov-green rounded border-slate-300 focus:ring-tngov-green mt-0.5"
            />
            <div>
              <h4 className="font-bold text-tngov-darkblue text-base">{t.c3Title}</h4>
              <p className="text-xs text-slate-600 font-medium">{t.c3Desc}</p>
            </div>
          </label>
        </div>

        {/* Replay button for TTS */}
        <div className="flex justify-end mb-4">
          <button
            type="button"
            onClick={() => speak(clauseTexts[currentClause] || clauseTexts[0], language)}
            className="text-sm font-bold text-tngov-blue hover:underline flex items-center space-x-1"
          >
            <span>🔊</span>
            <span>{language === 'ta' ? 'மீண்டும் கேளுங்கள்' : 'Replay'}</span>
          </button>
        </div>

        <button
          onClick={handleSubmit}
          disabled={loading || !voiceProcessing}
          className="w-full py-4 bg-tngov-green hover:bg-green-700 disabled:opacity-50 text-white font-extrabold text-lg rounded-xl shadow-lg transition-all min-h-[52px]"
        >
          {loading ? "பதிவாகிறது..." : t.acceptBtn}
        </button>
      </div>
    </div>
  );
}
