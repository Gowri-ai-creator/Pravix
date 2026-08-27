import React from 'react';

export default function Header({ currentStep, language, setLanguage }) {
  const titles = {
    ta: {
      dept: "தமிழ்நாடு அரசு — மக்கள் நல்வாழ்வுத் துறை",
      sub: "PRAVIX குரல்வழி ஆரம்ப சுகாதார மையம் (Voice-First Health Kiosk)",
    },
    en: {
      dept: "Government of Tamil Nadu — Health & Family Welfare Department",
      sub: "PRAVIX Voice-First Smart Primary Health Kiosk",
    },
    hi: {
      dept: "तमिलनाडु सरकार — स्वास्थ्य एवं परिवार कल्याण विभाग",
      sub: "PRAVIX वॉयस-फर्स्ट स्मार्ट स्वास्थ्य केंद्र",
    }
  };

  const currentTitle = titles[language] || titles.ta;

  const steps = [
    { id: 1, label: { ta: "மொழி", en: "Language", hi: "भाषा" } },
    { id: 2, label: { ta: "பதிவு", en: "Patient", hi: "पंजीकरण" } },
    { id: 3, label: { ta: "சம்மதம்", en: "Consent", hi: "सहमति" } },
    { id: 4, label: { ta: "உயிர்நிலைகள்", en: "Vitals", hi: "वाइटल्स" } },
    { id: 5, label: { ta: "குரல் வழி", en: "Voice Intake", hi: "वॉयस इनटेक" } },
    { id: 6, label: { ta: "முடிவு", en: "Result", hi: "परिणाम" } },
  ];

  return (
    <header className="bg-tngov-darkblue text-white shadow-lg border-b-4 border-tngov-gold">
      {/* Top Banner */}
      <div className="max-w-6xl mx-auto px-4 py-3 flex flex-col md:flex-row items-center justify-between gap-3">
        <div className="flex items-center space-x-4">
          <div className="w-14 h-14 bg-tngov-gold rounded-full flex items-center justify-center font-bold text-tngov-darkblue text-xl border-2 border-white shadow">
            TN
          </div>
          <div>
            <h1 className="text-lg md:text-xl font-bold tracking-wide text-amber-300">
              {currentTitle.dept}
            </h1>
            <p className="text-sm text-slate-200 font-medium">
              {currentTitle.sub}
            </p>
          </div>
        </div>

        {/* Quick Language Switcher */}
        <div className="flex items-center bg-tngov-blue p-1 rounded-lg border border-slate-600">
          <button
            onClick={() => setLanguage('ta')}
            className={`px-3 py-1 text-xs font-bold rounded ${
              language === 'ta' ? 'bg-tngov-gold text-tngov-darkblue' : 'text-slate-300 hover:text-white'
            }`}
          >
            தமிழ்
          </button>
          <button
            onClick={() => setLanguage('en')}
            className={`px-3 py-1 text-xs font-bold rounded ${
              language === 'en' ? 'bg-tngov-gold text-tngov-darkblue' : 'text-slate-300 hover:text-white'
            }`}
          >
            English
          </button>
          <button
            onClick={() => setLanguage('hi')}
            className={`px-3 py-1 text-xs font-bold rounded ${
              language === 'hi' ? 'bg-tngov-gold text-tngov-darkblue' : 'text-slate-300 hover:text-white'
            }`}
          >
            हिन्दी
          </button>
        </div>
      </div>

      {/* Kiosk Step Navigation Indicator */}
      <div className="bg-tngov-blue py-2 border-t border-blue-900">
        <div className="max-w-5xl mx-auto px-4 flex justify-between items-center text-xs md:text-sm font-semibold">
          {steps.map((s) => {
            const isActive = currentStep === s.id;
            const isCompleted = currentStep > s.id;
            return (
              <div key={s.id} className="flex items-center space-x-1">
                <div
                  className={`w-6 h-6 rounded-full flex items-center justify-center font-bold text-xs ${
                    isActive
                      ? 'bg-tngov-gold text-tngov-darkblue ring-2 ring-white'
                      : isCompleted
                      ? 'bg-tngov-green text-white'
                      : 'bg-slate-700 text-slate-400'
                  }`}
                >
                  {isCompleted ? '✓' : s.id}
                </div>
                <span
                  className={`hidden sm:inline ${
                    isActive ? 'text-amber-300 font-bold' : isCompleted ? 'text-slate-200' : 'text-slate-400'
                  }`}
                >
                  {s.label[language] || s.label.ta}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </header>
  );
}
