import React, { useState, useEffect, useRef } from 'react';
import useVoiceCapture from '../hooks/useVoiceCapture';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';
import VoiceNumberConfirm from './VoiceNumberConfirm';

/**
 * Voice-driven patient registration.
 *
 * Flow: speak name → capture → speak age → capture + confirm → speak gender
 * → capture → speak phone → capture + confirm → submit.
 *
 * Manual fields remain visible as fallback. Voice and manual both write to the
 * same React state variables — single source of truth per field.
 *
 * Bug Fix 2: sends `contact` (not `phone`) in the registration payload to
 * match backend PatientCreate schema.
 */

// Voice flow steps for new registration
const VOICE_STEPS = ['name', 'age', 'gender', 'phone', 'done'];

export default function PatientEntry({ language, patient, setPatient, onNext }) {
  const [isExisting, setIsExisting] = useState(false);
  const [patientIdInput, setPatientIdInput] = useState('');
  const [name, setName] = useState(patient?.name || '');
  const [age, setAge] = useState(patient?.age || '');
  const [gender, setGender] = useState(patient?.gender || 'male');
  const [phone, setPhone] = useState(patient?.contact || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Voice flow state
  const [voiceStep, setVoiceStep] = useState('name');
  const [voiceActive, setVoiceActive] = useState(true);
  const [showConfirm, setShowConfirm] = useState(false);
  const [pendingValue, setPendingValue] = useState(null);
  const stepStartedRef = useRef(false);

  const { speak } = useVoiceAnnounce({ language, enabled: false });
  const voiceText = useVoiceCapture({ language, mode: 'text' });
  const voiceNum = useVoiceCapture({ language, mode: 'number' });

  const labels = {
    ta: {
      title: "நோயாளி விவரங்கள் பதிவு",
      sub: "புதிய பதிவு அல்லது அடையாள எண் உள்ளீடு",
      newBtn: "புதிய நோயாளி பதிவு",
      existingBtn: "ஏற்கனவே உள்ள ID மூலம் உள்நுழைக",
      name: "முழு பெயர் (Full Name)",
      age: "வயது (Age)",
      gender: "பாலினம் (Gender)",
      male: "ஆண் (Male)",
      female: "பெண் (Female)",
      other: "மற்றவை (Other)",
      phone: "கைபேசி எண் (Phone Number)",
      idInput: "நோயாளி அடையாள எண் (Patient ID)",
      submitNew: "பதிவு செய்க ➔",
      submitExisting: "தேடுக ➔",
      // Voice prompts
      askName: "வணக்கம்! உங்கள் பெயரை சொல்லுங்கள்.",
      askAge: "உங்கள் வயது என்ன?",
      askGender: "உங்கள் பாலினம் சொல்லுங்கள். ஆண், பெண், அல்லது மற்றவை?",
      askPhone: "உங்கள் கைபேசி எண்ணை சொல்லுங்கள்.",
      voiceStatus: "🎙️ குரல் பதிவு செயலில்",
      tapToSpeak: "மைக்கை அமுக்கி பேசவும்",
    },
    en: {
      title: "Patient Registration & Identification",
      sub: "Enter your details to create a new health record or look up your Patient ID",
      newBtn: "New Registration",
      existingBtn: "Existing Patient ID",
      name: "Full Name",
      age: "Age (Years)",
      gender: "Gender",
      male: "Male",
      female: "Female",
      other: "Other",
      phone: "Phone Number",
      idInput: "Enter Patient ID",
      submitNew: "Register & Continue ➔",
      submitExisting: "Lookup Patient ➔",
      askName: "Hello! Please say your full name.",
      askAge: "What is your age?",
      askGender: "What is your gender? Say male, female, or other.",
      askPhone: "Please say your phone number.",
      voiceStatus: "🎙️ Voice capture active",
      tapToSpeak: "Tap microphone to speak",
    },
    hi: {
      title: "मरीज़ पंजीकरण और पहचान",
      sub: "नया रिकॉर्ड बनाने के लिए अपना विवरण दर्ज करें",
      newBtn: "नया पंजीकरण",
      existingBtn: "मौजूदा मरीज़ आईडी",
      name: "पूरा नाम",
      age: "आयु (वर्ष)",
      gender: "लिंग",
      male: "पुरुष",
      female: "महिला",
      other: "अन्य",
      phone: "फ़ोन नंबर",
      idInput: "मरीज़ आईडी दर्ज करें",
      submitNew: "पंजीकरण करें ➔",
      submitExisting: "खोजें ➔",
      askName: "नमस्ते! अपना पूरा नाम बोलें।",
      askAge: "आपकी आयु क्या है?",
      askGender: "अपना लिंग बताएं। पुरुष, महिला, या अन्य?",
      askPhone: "अपना फ़ोन नंबर बोलें।",
      voiceStatus: "🎙️ वॉयस कैप्चर सक्रिय",
      tapToSpeak: "बोलने के लिए माइक दबाएं",
    }
  };

  const l = labels[language] || labels.ta;

  // Gender word matching
  const genderMap = {
    male: ['male', 'ஆண்', 'ஆண', 'पुरुष', 'man', 'boy'],
    female: ['female', 'பெண்', 'பெண', 'महिला', 'woman', 'girl'],
    other: ['other', 'மற்றவை', 'अन्य'],
  };

  // ---- Voice flow: prompt the current step ----
  useEffect(() => {
    if (!voiceActive || isExisting) return;

    const promptMap = {
      name: l.askName,
      age: l.askAge,
      gender: l.askGender,
      phone: l.askPhone,
    };

    if (promptMap[voiceStep] && !stepStartedRef.current) {
      stepStartedRef.current = true;
      speak(promptMap[voiceStep], language);

      // Start mic after TTS plays
      const timer = setTimeout(() => {
        if (voiceStep === 'age') {
          voiceNum.start();
        } else {
          voiceText.start();
        }
      }, 2500);

      return () => clearTimeout(timer);
    }
  }, [voiceStep, voiceActive, isExisting]);

  // ---- Process voice results per step ----

  // Name capture
  useEffect(() => {
    if (voiceStep !== 'name' || !voiceText.transcript) return;
    const captured = voiceText.transcript.trim();
    if (captured) {
      setName(captured); // writes to same state as manual input
      stepStartedRef.current = false;
      setVoiceStep('age');
    }
  }, [voiceText.transcript, voiceStep]);

  // Age capture (number mode)
  useEffect(() => {
    if (voiceStep !== 'age' || voiceNum.parsedNumber == null) return;
    if (voiceNum.parsedNumber !== null) {
      const ageVal = Math.round(voiceNum.parsedNumber);
      setAge(String(ageVal)); // same state as manual
      setPendingValue(ageVal);
      setShowConfirm(true);
    }
  }, [voiceNum.parsedNumber, voiceStep]);

  // Gender capture
  useEffect(() => {
    if (voiceStep !== 'gender' || !voiceText.transcript) return;
    const spoken = voiceText.transcript.trim().toLowerCase();
    const words = spoken.split(/\s+/);

    for (const [gVal, gWords] of Object.entries(genderMap)) {
      if (words.some(w => gWords.includes(w))) {
        setGender(gVal); // same state as dropdown
        stepStartedRef.current = false;
        setVoiceStep('phone');
        return;
      }
    }
    // Didn't match — re-prompt
    stepStartedRef.current = false;
  }, [voiceText.transcript, voiceStep]);

  // Phone capture
  useEffect(() => {
    if (voiceStep !== 'phone' || !voiceText.transcript) return;
    const spoken = voiceText.transcript.trim();
    // Strip non-digits from spoken phone
    const digits = spoken.replace(/\D/g, '');
    if (digits.length >= 5) {
      setPhone(digits); // same state as manual input
      setPendingValue(digits);
      setShowConfirm(true);
    }
  }, [voiceText.transcript, voiceStep]);

  // ---- Confirmation handlers ----
  const handleConfirm = (val) => {
    setShowConfirm(false);
    setPendingValue(null);
    stepStartedRef.current = false;

    if (voiceStep === 'age') {
      setAge(String(val));
      setVoiceStep('gender');
    } else if (voiceStep === 'phone') {
      setPhone(String(val));
      setVoiceStep('done');
    }
  };

  const handleReject = () => {
    setShowConfirm(false);
    setPendingValue(null);
    stepStartedRef.current = false;
    // re-prompt same step by resetting
  };

  const handleManualOverride = (val) => {
    // Writes to the SAME state variable
    if (voiceStep === 'age') {
      setAge(String(val));
    } else if (voiceStep === 'phone') {
      setPhone(String(val));
    }
  };

  // ---- Submission handlers ----
  const handleNewRegistration = async (e) => {
    e.preventDefault();
    if (!name || !age || !phone) {
      setError(language === 'ta' ? "அனைத்து விவரங்களையும் நிரப்பவும்" : "Please fill in all required fields.");
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await fetch('/patients/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          age: parseInt(age, 10),
          gender,
          contact: phone,          // Bug Fix 2: was `phone`, backend expects `contact`
          language_pref: language
        })
      });

      if (!res.ok) {
        throw new Error('Registration failed');
      }

      const data = await res.json();
      setPatient(data);
      onNext();
    } catch (err) {
      setError(language === 'ta' ? "பதிவு செய்வதில் பிழை ஏற்பட்டது. மீண்டும் முயற்சிக்கவும்." : "Registration failed. Please check backend API.");
    } finally {
      setLoading(false);
    }
  };

  const handleExistingLookup = async (e) => {
    e.preventDefault();
    if (!patientIdInput) {
      setError(language === 'ta' ? "நோயாளி ID ஐ உள்ளிடவும்" : "Please enter Patient ID");
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`/patients/${patientIdInput}`);
      if (!res.ok) {
        throw new Error('Patient not found');
      }
      const data = await res.json();
      setPatient(data);
      onNext();
    } catch (err) {
      setError(language === 'ta' ? "அடையாள எண் காணப்படவில்லை" : "Patient ID not found. Please register as new patient.");
    } finally {
      setLoading(false);
    }
  };

  // Determine which field is actively being voice-captured
  const activeVoiceField = voiceActive && !isExisting ? voiceStep : null;

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8">
        <h2 className="text-2xl font-extrabold text-tngov-darkblue mb-1 text-center">
          {l.title}
        </h2>
        <p className="text-slate-600 text-sm text-center mb-6 font-medium">
          {l.sub}
        </p>

        {/* Toggle Mode Buttons */}
        <div className="flex bg-slate-100 p-1.5 rounded-xl mb-6 border border-slate-200">
          <button
            type="button"
            onClick={() => setIsExisting(false)}
            className={`flex-1 py-3 text-sm font-bold rounded-lg transition-all ${
              !isExisting ? 'bg-tngov-blue text-white shadow' : 'text-slate-600 hover:text-tngov-blue'
            }`}
          >
            {l.newBtn}
          </button>
          <button
            type="button"
            onClick={() => setIsExisting(true)}
            className={`flex-1 py-3 text-sm font-bold rounded-lg transition-all ${
              isExisting ? 'bg-tngov-blue text-white shadow' : 'text-slate-600 hover:text-tngov-blue'
            }`}
          >
            {l.existingBtn}
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-300 text-red-800 rounded-lg text-sm font-bold">
            ⚠️ {error}
          </div>
        )}

        {/* Voice status indicator */}
        {voiceActive && !isExisting && voiceStep !== 'done' && (
          <div className="mb-4 p-3 bg-tngov-lightgreen border border-tngov-green rounded-xl flex items-center space-x-2">
            <span className="text-xl animate-pulse">🎙️</span>
            <span className="text-sm font-bold text-tngov-green">{l.voiceStatus}</span>
            {(voiceText.isListening || voiceNum.isListening) && (
              <span className="text-xs font-semibold text-green-700 animate-pulse ml-auto">{l.tapToSpeak}</span>
            )}
          </div>
        )}

        {!isExisting ? (
          <form onSubmit={handleNewRegistration} className="space-y-4">
            {/* Name field */}
            <div className={activeVoiceField === 'name' ? 'ring-2 ring-tngov-green rounded-lg p-1' : ''}>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.name}</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. K. Muthu"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              {/* Age field */}
              <div className={activeVoiceField === 'age' ? 'ring-2 ring-tngov-green rounded-lg p-1' : ''}>
                <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.age}</label>
                <input
                  type="number"
                  required
                  min="1"
                  max="120"
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  placeholder="e.g. 45"
                  className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
                />
              </div>

              {/* Gender field */}
              <div className={activeVoiceField === 'gender' ? 'ring-2 ring-tngov-green rounded-lg p-1' : ''}>
                <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.gender}</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg bg-white"
                >
                  <option value="male">{l.male}</option>
                  <option value="female">{l.female}</option>
                  <option value="other">{l.other}</option>
                </select>
              </div>
            </div>

            {/* Phone field */}
            <div className={activeVoiceField === 'phone' ? 'ring-2 ring-tngov-green rounded-lg p-1' : ''}>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.phone}</label>
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="e.g. 9876543210"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
              />
            </div>

            {/* Number confirmation overlay */}
            {showConfirm && voiceStep === 'age' && (
              <VoiceNumberConfirm
                value={pendingValue}
                language={language}
                fieldLabel={l.age}
                onConfirm={handleConfirm}
                onReject={handleReject}
                onManualOverride={handleManualOverride}
              />
            )}
            {showConfirm && voiceStep === 'phone' && (
              <VoiceNumberConfirm
                value={pendingValue}
                language={language}
                fieldLabel={l.phone}
                onConfirm={handleConfirm}
                onReject={handleReject}
                onManualOverride={(val) => setPhone(String(val))}
              />
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-4 bg-tngov-green hover:bg-green-700 text-white font-extrabold text-lg rounded-xl shadow-lg mt-4 min-h-[52px]"
            >
              {loading ? "பதிவு செய்யப்படுகிறது..." : l.submitNew}
            </button>
          </form>
        ) : (
          <form onSubmit={handleExistingLookup} className="space-y-4 py-4">
            <div>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.idInput}</label>
              <input
                type="number"
                required
                value={patientIdInput}
                onChange={(e) => setPatientIdInput(e.target.value)}
                placeholder="e.g. 1"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-xl font-bold text-center"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-4 bg-tngov-blue hover:bg-tngov-darkblue text-white font-extrabold text-lg rounded-xl shadow-lg min-h-[52px]"
            >
              {loading ? "தேடப்படுகிறது..." : l.submitExisting}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
