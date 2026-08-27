import React, { useState } from 'react';

export default function VitalsEntry({ language, patient, setVitals, onNext }) {
  const [temperature, setTemperature] = useState('37.0');
  const [pulse, setPulse] = useState('75');
  const [spo2, setSpo2] = useState('98');
  const [sysBp, setSysBp] = useState('120');
  const [diaBp, setDiaBp] = useState('80');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const labels = {
    ta: {
      title: "உயிர்நிலைகள் உள்ளீடு (Vitals Intake)",
      sub: "நோயாளியின் உடல் வெப்பநிலை, ரத்த அழுத்தம் மற்றும் ஆக்ஸிஜன் அளவு",
      temp: "உடல் வெப்பநிலை (°C)",
      pulse: "நாடித் துடிப்பு (BPM)",
      spo2: "ஆக்ஸிஜன் அளவு (SpO2 %)",
      bp: "ரத்த அழுத்தம் (Systolic / Diastolic BP)",
      submit: "உயிர்நிலைகளைச் சேமி ➔",
    },
    en: {
      title: "Vitals Intake Record",
      sub: "Enter measured body temperature, pulse, SpO2, and blood pressure",
      temp: "Body Temperature (°C)",
      pulse: "Pulse Rate (BPM)",
      spo2: "Oxygen Saturation (SpO2 %)",
      bp: "Blood Pressure (Systolic / Diastolic mmHg)",
      submit: "Save Vitals & Continue ➔",
    },
    hi: {
      title: "वाइटल्स डेटा संग्रह",
      sub: "शारीरिक तापमान, पल्स, SpO2 और रक्तचाप दर्ज करें",
      temp: "शरीर का तापमान (°C)",
      pulse: "पल्स दर (BPM)",
      spo2: "ऑक्सीजन स्तर (SpO2 %)",
      bp: "रक्तचाप (Systolic / Diastolic)",
      submit: "सहेजें और आगे बढ़ें ➔",
    }
  };

  const l = labels[language] || labels.ta;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!patient?.id) {
      setError("Patient ID missing");
      return;
    }

    setLoading(true);
    setError('');

    const payload = {
      patient_id: patient.id,
      temperature_celsius: parseFloat(temperature),
      pulse_rate: parseInt(pulse, 10),
      spo2_percentage: parseInt(spo2, 10),
      blood_pressure_systolic: parseInt(sysBp, 10),
      blood_pressure_diastolic: parseInt(diaBp, 10),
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

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8">
        <h2 className="text-2xl font-extrabold text-tngov-darkblue mb-1 text-center">
          {l.title}
        </h2>
        <p className="text-xs text-slate-500 text-center mb-6 font-semibold">
          {l.sub}
        </p>

        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-300 text-red-800 rounded-lg text-sm font-bold">
            ⚠️ {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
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

            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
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

            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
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

            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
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
                  className="w-1/2 px-2 py-2 text-lg font-extrabold text-tngov-darkblue rounded-lg border-2 border-slate-300 text-center bg-white"
                />
                <span className="self-center font-bold text-slate-400">/</span>
                <input
                  type="number"
                  required
                  placeholder="Dia"
                  value={diaBp}
                  onChange={(e) => setDiaBp(e.target.value)}
                  className="w-1/2 px-2 py-2 text-lg font-extrabold text-tngov-darkblue rounded-lg border-2 border-slate-300 text-center bg-white"
                />
              </div>
            </div>
          </div>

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
