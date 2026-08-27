import React, { useEffect, useRef } from 'react';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';

/**
 * Telemedicine waiting screen with spoken status updates.
 *
 * On mount, speaks the waiting message aloud.
 * Re-announces every ~60 seconds if the patient is still on this screen.
 */

export default function TelemedicineWait({ language, patient, onReset }) {
  const intervalRef = useRef(null);

  const handleDownloadPdf = () => {
    if (!patient?.id) return;
    window.open(`/reports/${patient.id}/pdf`, '_blank');
  };

  const texts = {
    ta: {
      title: "மருத்துவர் ஆலோசனை காத்திருப்பு அறை",
      sub: "அரசு மருத்துவ மையம் — PRAVIX Telemedicine Desk",
      statusMsg: "உங்கள் பதிவு வெற்றிகரமாக முடிந்தது. கடமை மருத்துவர் உங்களை அழைப்பார்.",
      pdfBtn: "📄 மருத்துவ விஜய அறிக்கையைப் பதிவிறக்குக (Download PDF Report)",
      resetBtn: "🔄 புதிய நோயாளி பதிவு (New Patient Registration)",
      waitAnnounce: "நீங்கள் வரிசையில் உள்ளீர்கள். மருத்துவர் உங்களை விரைவில் அழைப்பார். தயவுசெய்து காத்திருங்கள்.",
    },
    en: {
      title: "Telemedicine Consultation Waiting Desk",
      sub: "Government Primary Health Centre — PRAVIX Portal",
      statusMsg: "Your triage record is active. A duty doctor will connect with your session shortly.",
      pdfBtn: "📄 Download Clinical Visit PDF Report",
      resetBtn: "🔄 Start New Patient Kiosk Session",
      waitAnnounce: "You are in the queue. A duty doctor will connect with you shortly. Please wait.",
    },
    hi: {
      title: "टेलीमेडिसिन परामर्श प्रतीक्षा कक्ष",
      sub: "सरकारी प्राथमिक स्वास्थ्य केंद्र",
      statusMsg: "आपका रिकॉर्ड सक्रिय है। डॉक्टर आपसे शीघ्र ही जुड़ेंगे।",
      pdfBtn: "📄 रिपोर्ट डाउनलोड करें (PDF)",
      resetBtn: "🔄 नया सत्र शुरू करें",
      waitAnnounce: "आप कतार में हैं। डॉक्टर शीघ्र ही आपसे जुड़ेंगे। कृपया प्रतीक्षा करें।",
    }
  };

  const t = texts[language] || texts.ta;

  // Speak initial waiting message on mount
  const { isSpeaking, replay, speak } = useVoiceAnnounce({
    text: t.waitAnnounce,
    language,
    enabled: true,
  });

  // Re-announce every 60 seconds
  useEffect(() => {
    intervalRef.current = setInterval(() => {
      speak(t.waitAnnounce, language);
    }, 60000);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [language]);

  return (
    <div className="max-w-2xl mx-auto py-8 px-4 text-center">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-8 space-y-6">
        <div className="inline-block bg-tngov-lightblue p-4 rounded-full">
          <span className="text-4xl animate-bounce inline-block">🏥</span>
        </div>

        <h2 className="text-2xl font-extrabold text-tngov-darkblue">
          {t.title}
        </h2>
        <p className="text-xs text-slate-500 font-bold uppercase tracking-wider">
          {t.sub}
        </p>

        <div className="bg-tngov-lightgreen border border-tngov-green p-6 rounded-xl text-tngov-darkblue">
          <span className="text-3xl block mb-2">✅</span>
          <p className="text-lg font-bold">
            {t.statusMsg}
          </p>
        </div>

        {/* Voice replay */}
        <button
          type="button"
          onClick={replay}
          className="text-sm font-bold text-tngov-blue hover:underline flex items-center justify-center space-x-1 mx-auto"
        >
          <span className={isSpeaking ? 'animate-pulse' : ''}>🔊</span>
          <span>{language === 'ta' ? 'மீண்டும் கேளுங்கள்' : 'Replay announcement'}</span>
        </button>

        <div className="space-y-4 pt-4">
          <button
            onClick={handleDownloadPdf}
            className="w-full py-4 bg-tngov-green hover:bg-green-700 text-white font-extrabold text-lg rounded-xl shadow-lg flex items-center justify-center space-x-2 min-h-[52px]"
          >
            <span>{t.pdfBtn}</span>
          </button>

          <button
            onClick={onReset}
            className="w-full py-3 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-base rounded-xl transition-all"
          >
            {t.resetBtn}
          </button>
        </div>
      </div>
    </div>
  );
}
