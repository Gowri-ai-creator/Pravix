import React, { useState } from 'react';

export default function ConsentScreen({ language, patient, onNext }) {
  const [dataSharing, setDataSharing] = useState(true);
  const [voiceProcessing, setVoiceProcessing] = useState(true);
  const [aiAnalysis, setAiAnalysis] = useState(true);
  const [loading, setLoading] = useState(false);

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
    }
  };

  const t = textMap[language] || textMap.ta;

  const handleSubmit = async () => {
    if (!patient?.id) {
      onNext();
      return;
    }

    setLoading(true);
    try {
      await fetch(`/patients/${patient.id}/consent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          consent_type: "general_triage",
          granted: true
        })
      });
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

        <div className="space-y-4 mb-8 bg-slate-50 p-4 rounded-xl border border-slate-200">
          <label className="flex items-start space-x-3 p-3 bg-white rounded-lg border border-slate-200 cursor-pointer">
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

          <label className="flex items-start space-x-3 p-3 bg-white rounded-lg border border-slate-200 cursor-pointer">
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

          <label className="flex items-start space-x-3 p-3 bg-white rounded-lg border border-slate-200 cursor-pointer">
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
