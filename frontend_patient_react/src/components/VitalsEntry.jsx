import React, { useState, useEffect, useRef } from 'react';
import useVoiceCapture from '../hooks/useVoiceCapture';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';
import VoiceNumberConfirm from './VoiceNumberConfirm';

/**
 * Voice-driven vitals entry with mandatory number confirmation.
 *
 * Bug Fix 1: Sends correct payload keys to match backend VitalRecordCreate schema:
 *   temperature (not temperature_celsius)
 *   pulse (not pulse_rate)
 *   spo2 (not spo2_percentage)
 *   bp_systolic (not blood_pressure_systolic)
 *   bp_diastolic (not blood_pressure_diastolic)
 *
 * Voice flow: for each vital, speak the question → capture via mode:"number"
 * → VoiceNumberConfirm → accept or re-capture. Manual inputs visible as fallback
 * and write to the SAME state variables as voice capture.
 */

const VITAL_FIELDS = ['temperature', 'pulse', 'spo2', 'sysBp', 'diaBp'];

export default function VitalsEntry({ language, patient, setVitals, onNext }) {
  // Single source of truth — voice and manual both write here
  const [temperature, setTemperature] = useState('37.0');
  const [pulse, setPulse] = useState('75');
  const [spo2, setSpo2] = useState('98');
  const [sysBp, setSysBp] = useState('120');
  const [diaBp, setDiaBp] = useState('80');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Voice flow state
  const [voiceActive, setVoiceActive] = useState(true);
  const [currentField, setCurrentField] = useState(0); // index into VITAL_FIELDS
  const [showConfirm, setShowConfirm] = useState(false);
  const [pendingValue, setPendingValue] = useState(null);
  const [voiceFlowDone, setVoiceFlowDone] = useState(false);
  const stepStartedRef = useRef(false);

  const { speak } = useVoiceAnnounce({ language, enabled: false });
  const voiceNum = useVoiceCapture({ language, mode: 'number' });

  const labels = {
    ta: {
      title: "உயிர்நிலைகள் உள்ளீடு (Vitals Intake)",
      sub: "நோயாளியின் உடல் வெப்பநிலை, ரத்த அழுத்தம் மற்றும் ஆக்ஸிஜன் அளவு",
      temp: "உடல் வெப்பநிலை (°C)",
      pulse: "நாடித் துடிப்பு (BPM)",
      spo2: "ஆக்ஸிஜன் அளவு (SpO2 %)",
      bp: "ரத்த அழுத்தம் (Systolic / Diastolic BP)",
      submit: "உயிர்நிலைகளைச் சேமி ➔",
      voiceStatus: "🎙️ குரல் வழி உயிர்நிலை பதிவு",
      // Voice prompts
      askTemp: "உங்கள் உடல் வெப்பநிலை என்ன? டிகிரி செல்சியஸில் சொல்லுங்கள்.",
      askPulse: "உங்கள் நாடித் துடிப்பு எவ்வளவு?",
      askSpo2: "உங்கள் ஆக்ஸிஜன் அளவு எவ்வளவு சதவீதம்?",
      askSysBp: "உங்கள் ரத்த அழுத்தத்தின் மேல் எண் என்ன? சிஸ்டாலிக் மதிப்பைச் சொல்லுங்கள்.",
      askDiaBp: "ரத்த அழுத்தத்தின் கீழ் எண் என்ன? டயஸ்டாலிக் மதிப்பைச் சொல்லுங்கள்.",
    },
    en: {
      title: "Vitals Intake Record",
      sub: "Enter measured body temperature, pulse, SpO2, and blood pressure",
      temp: "Body Temperature (°C)",
      pulse: "Pulse Rate (BPM)",
      spo2: "Oxygen Saturation (SpO2 %)",
      bp: "Blood Pressure (Systolic / Diastolic mmHg)",
      submit: "Save Vitals & Continue ➔",
      voiceStatus: "🎙️ Voice vitals capture active",
      askTemp: "What is your body temperature in degrees Celsius?",
      askPulse: "What is your pulse rate?",
      askSpo2: "What is your oxygen saturation percentage?",
      askSysBp: "What is your systolic blood pressure? The top number.",
      askDiaBp: "What is your diastolic blood pressure? The bottom number.",
    },
    hi: {
      title: "वाइटल्स डेटा संग्रह",
      sub: "शारीरिक तापमान, पल्स, SpO2 और रक्तचाप दर्ज करें",
      temp: "शरीर का तापमान (°C)",
      pulse: "पल्स दर (BPM)",
      spo2: "ऑक्सीजन स्तर (SpO2 %)",
      bp: "रक्तचाप (Systolic / Diastolic)",
      submit: "सहेजें और आगे बढ़ें ➔",
      voiceStatus: "🎙️ वॉयस वाइटल्स कैप्चर सक्रिय",
      askTemp: "आपके शरीर का तापमान क्या है? डिग्री सेल्सियस में बताएं।",
      askPulse: "आपकी पल्स दर क्या है?",
      askSpo2: "आपका ऑक्सीजन स्तर कितना प्रतिशत है?",
      askSysBp: "आपका सिस्टोलिक ब्लड प्रेशर क्या है? ऊपर की संख्या।",
      askDiaBp: "आपका डायस्टोलिक ब्लड प्रेशर क्या है? नीचे की संख्या।",
    }
  };

  const l = labels[language] || labels.ta;

  // Map field index to prompts and labels
  const fieldConfig = [
    { key: 'temperature', prompt: l.askTemp, label: l.temp, get: () => temperature, set: setTemperature, step: '0.1' },
    { key: 'pulse', prompt: l.askPulse, label: l.pulse, get: () => pulse, set: setPulse, step: '1' },
    { key: 'spo2', prompt: l.askSpo2, label: l.spo2, get: () => spo2, set: setSpo2, step: '1' },
    { key: 'sysBp', prompt: l.askSysBp, label: l.bp + ' (Sys)', get: () => sysBp, set: setSysBp, step: '1' },
    { key: 'diaBp', prompt: l.askDiaBp, label: l.bp + ' (Dia)', get: () => diaBp, set: setDiaBp, step: '1' },
  ];

  // ---- Voice flow: prompt the current vital ----
  useEffect(() => {
    if (!voiceActive || voiceFlowDone || showConfirm || currentField >= fieldConfig.length) return;

    if (!stepStartedRef.current) {
      stepStartedRef.current = true;
      const config = fieldConfig[currentField];

      speak(config.prompt, language);

      // Start mic after TTS plays
      const timer = setTimeout(() => {
        voiceNum.start();
      }, 3000);

      return () => clearTimeout(timer);
    }
  }, [currentField, voiceActive, voiceFlowDone, showConfirm]);

  // ---- Process captured number ----
  useEffect(() => {
    if (voiceFlowDone || showConfirm) return;
    if (voiceNum.parsedNumber == null) return;

    const config = fieldConfig[currentField];
    if (!config) return;

    const val = config.key === 'temperature'
      ? voiceNum.parsedNumber
      : Math.round(voiceNum.parsedNumber);

    // Write to the SAME state as manual input
    config.set(String(val));
    setPendingValue(val);
    setShowConfirm(true);
  }, [voiceNum.parsedNumber]);

  // ---- Confirmation handlers ----
  const handleConfirm = (confirmedVal) => {
    setShowConfirm(false);
    setPendingValue(null);
    stepStartedRef.current = false;

    const config = fieldConfig[currentField];
    config.set(String(confirmedVal)); // write to SAME state

    if (currentField < fieldConfig.length - 1) {
      setCurrentField(prev => prev + 1);
    } else {
      setVoiceFlowDone(true);
    }
  };

  const handleReject = () => {
    setShowConfirm(false);
    setPendingValue(null);
    stepStartedRef.current = false;
    // Will re-prompt the same field
  };

  const handleManualOverride = (val) => {
    // Write to the SAME state variable
    const config = fieldConfig[currentField];
    config.set(String(val));
  };

  // ---- Submit with CORRECT field names (Bug Fix 1) ----
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!patient?.id) {
      setError("Patient ID missing");
      return;
    }

    setLoading(true);
    setError('');

    // Bug Fix 1: use correct field names matching VitalRecordCreate schema
    const payload = {
      patient_id: patient.id,
      temperature: parseFloat(temperature),    // was temperature_celsius
      pulse: parseInt(pulse, 10),              // was pulse_rate
      spo2: parseInt(spo2, 10),                // was spo2_percentage
      bp_systolic: parseInt(sysBp, 10),        // was blood_pressure_systolic
      bp_diastolic: parseInt(diaBp, 10),       // was blood_pressure_diastolic
    };

    try {
      const res = await fetch('/vitals/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail?.[0]?.msg || 'Invalid vitals ranges');
      }

      const vitalsData = await res.json();
      setVitals(vitalsData);
      onNext();
    } catch (err) {
      setError(err.message || "Error recording vitals");
    } finally {
      setLoading(false);
    }
  };

  const activeField = voiceActive && !voiceFlowDone ? VITAL_FIELDS[currentField] : null;

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8">
        <h2 className="text-2xl font-extrabold text-tngov-darkblue mb-1 text-center">
          {l.title}
        </h2>
        <p className="text-xs text-slate-500 text-center mb-6 font-semibold">
          {l.sub}
        </p>

        {/* Voice status indicator */}
        {voiceActive && !voiceFlowDone && (
          <div className="mb-4 p-3 bg-tngov-lightgreen border border-tngov-green rounded-xl flex items-center space-x-2">
            <span className="text-xl animate-pulse">🎙️</span>
            <span className="text-sm font-bold text-tngov-green">{l.voiceStatus}</span>
            {voiceNum.isListening && (
              <span className="text-xs font-semibold text-green-700 animate-pulse ml-auto">
                {language === 'ta' ? 'கேட்கிறது...' : 'Listening...'}
              </span>
            )}
          </div>
        )}

        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-300 text-red-800 rounded-lg text-sm font-bold">
            ⚠️ {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Temperature */}
            <div className={`bg-slate-50 p-4 rounded-xl border-2 transition-all ${
              activeField === 'temperature' ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
            }`}>
              <label className="block text-xs font-bold text-tngov-darkblue uppercase mb-1">
                🌡️ {l.temp}
              </label>
              <input
                type="number"
                step="0.1"
                required
                min="30"
                max="45"
                value={temperature}
                onChange={(e) => setTemperature(e.target.value)}
                className="w-full px-3 py-2 text-xl font-extrabold text-tngov-darkblue rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-center bg-white"
              />
            </div>

            {/* Pulse */}
            <div className={`bg-slate-50 p-4 rounded-xl border-2 transition-all ${
              activeField === 'pulse' ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
            }`}>
              <label className="block text-xs font-bold text-tngov-darkblue uppercase mb-1">
                ❤️ {l.pulse}
              </label>
              <input
                type="number"
                required
                min="30"
                max="220"
                value={pulse}
                onChange={(e) => setPulse(e.target.value)}
                className="w-full px-3 py-2 text-xl font-extrabold text-tngov-darkblue rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-center bg-white"
              />
            </div>

            {/* SpO2 */}
            <div className={`bg-slate-50 p-4 rounded-xl border-2 transition-all ${
              activeField === 'spo2' ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
            }`}>
              <label className="block text-xs font-bold text-tngov-darkblue uppercase mb-1">
                🫁 {l.spo2}
              </label>
              <input
                type="number"
                required
                min="50"
                max="100"
                value={spo2}
                onChange={(e) => setSpo2(e.target.value)}
                className="w-full px-3 py-2 text-xl font-extrabold text-tngov-darkblue rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-center bg-white"
              />
            </div>

            {/* Blood Pressure */}
            <div className={`bg-slate-50 p-4 rounded-xl border-2 transition-all ${
              (activeField === 'sysBp' || activeField === 'diaBp') ? 'border-tngov-green ring-2 ring-tngov-green' : 'border-slate-200'
            }`}>
              <label className="block text-xs font-bold text-tngov-darkblue uppercase mb-1">
                🩸 {l.bp}
              </label>
              <div className="flex space-x-2">
                <input
                  type="number"
                  required
                  placeholder="Sys"
                  value={sysBp}
                  onChange={(e) => setSysBp(e.target.value)}
                  className={`w-1/2 px-2 py-2 text-lg font-extrabold text-tngov-darkblue rounded-lg border-2 text-center bg-white ${
                    activeField === 'sysBp' ? 'border-tngov-green' : 'border-slate-300'
                  }`}
                />
                <span className="self-center font-bold text-slate-400">/</span>
                <input
                  type="number"
                  required
                  placeholder="Dia"
                  value={diaBp}
                  onChange={(e) => setDiaBp(e.target.value)}
                  className={`w-1/2 px-2 py-2 text-lg font-extrabold text-tngov-darkblue rounded-lg border-2 text-center bg-white ${
                    activeField === 'diaBp' ? 'border-tngov-green' : 'border-slate-300'
                  }`}
                />
              </div>
            </div>
          </div>

          {/* Number confirmation overlay */}
          {showConfirm && pendingValue !== null && (
            <VoiceNumberConfirm
              value={pendingValue}
              language={language}
              fieldLabel={fieldConfig[currentField]?.label || ''}
              onConfirm={handleConfirm}
              onReject={handleReject}
              onManualOverride={handleManualOverride}
            />
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-4 bg-tngov-green hover:bg-green-700 text-white font-extrabold text-lg rounded-xl shadow-lg mt-4 min-h-[52px]"
          >
            {loading ? "சேமிக்கப்படுகிறது..." : l.submit}
          </button>
        </form>
      </div>
    </div>
  );
}
