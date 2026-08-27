import React from 'react';

export default function LanguageSelect({ language, setLanguage, onNext }) {
  const languages = [
    {
      id: 'ta',
      title: 'தமிழ்',
      subtitle: 'Tamil',
      description: 'தமிழ் மொழியில் குரல் மூலம் தொடர கிளிக் செய்யவும்',
      icon: '🏛️',
    },
    {
      id: 'en',
      title: 'English',
      subtitle: 'ஆங்கிலம்',
      description: 'Click here to proceed in English using Voice Assistance',
      icon: '🌐',
    },
    {
      id: 'hi',
      title: 'हिन्दी',
      subtitle: 'Hindi',
      description: 'वॉयस सहायता का उपयोग करके हिंदी में आगे बढ़ें',
      icon: '🇮🇳',
    },
  ];

  const handleSelect = (langId) => {
    setLanguage(langId);
  };

  return (
    <div className="max-w-3xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8 text-center">
        <div className="inline-block bg-tngov-lightblue p-3 rounded-full mb-4">
          <span className="text-3xl">🔊</span>
        </div>
        <h2 className="text-2xl md:text-3xl font-extrabold text-tngov-darkblue mb-2">
          உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்
        </h2>
        <p className="text-slate-600 text-lg mb-8 font-medium">
          Select Your Preferred Language for Voice Intake
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          {languages.map((lang) => {
            const isSelected = language === lang.id;
            return (
              <button
                key={lang.id}
                onClick={() => handleSelect(lang.id)}
                className={`p-6 rounded-xl border-4 text-left transition-all duration-200 flex flex-col justify-between min-h-[160px] ${
                  isSelected
                    ? 'border-tngov-green bg-tngov-lightgreen shadow-lg scale-105 ring-2 ring-tngov-green'
                    : 'border-slate-200 bg-slate-50 hover:bg-white hover:border-tngov-blue hover:shadow-md'
                }`}
              >
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-3xl">{lang.icon}</span>
                    {isSelected && (
                      <span className="w-7 h-7 bg-tngov-green text-white rounded-full flex items-center justify-center font-bold text-sm">
                        ✓
                      </span>
                    )}
                  </div>
                  <h3 className="text-2xl font-extrabold text-tngov-darkblue">
                    {lang.title}
                  </h3>
                  <span className="text-sm font-semibold text-slate-500">
                    {lang.subtitle}
                  </span>
                </div>
                <p className="text-xs text-slate-600 mt-4 leading-relaxed font-medium">
                  {lang.description}
                </p>
              </button>
            );
          })}
        </div>

        <button
          onClick={onNext}
          className="w-full md:w-auto px-12 py-4 bg-tngov-green hover:bg-green-700 text-white font-extrabold text-xl rounded-xl shadow-lg transition-all transform hover:-translate-y-0.5 active:translate-y-0 min-h-[56px]"
        >
          {language === 'ta'
            ? 'அடுத்து தொடர்க ➔'
            : language === 'hi'
            ? 'आगे बढ़ें ➔'
            : 'Continue to Patient Registration ➔'}
        </button>
      </div>
    </div>
  );
}
