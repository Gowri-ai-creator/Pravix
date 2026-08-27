import React, { useEffect } from 'react';
import useVoiceAnnounce from '../hooks/useVoiceAnnounce';

/**
 * Triage result screen with spoken output.
 *
 * On mount, speaks the risk level and recommended action aloud in the
 * patient's language via useVoiceAnnounce. Visual color-coded banner
 * remains unchanged — voice is additive, not a replacement, since this
 * is critical safety information the patient should both see and hear.
 */

export default function TriageResult({ language, patient, triageResult, onNext }) {
  const riskLevel = triageResult?.risk_level || 'GREEN';

  const riskConfig = {
    RED: {
      color: 'bg-red-600 border-red-700 text-white',
      badge: 'bg-white text-red-700 font-extrabold',
      icon: '🚨',
      title: {
        ta: "அவசர சிகிச்சை தேவை (RED EMERGENCY PATH)",
        en: "IMMEDIATE EMERGENCY CARE REQUIRED (RED PRIORITY)",
        hi: "तत्काल आपातकालीन सहायता आवश्यक",
      },
      action: {
        ta: "உடனடியாக அவசர சிகிச்சை அறைக்கு செல்லவும். மருத்துவர் எச்சரிக்கப்பட்டுள்ளார்.",
        en: "Please proceed immediately to the Emergency Room. Duty Doctors have been notified.",
        hi: "कृपया तुरंत आपातकालीन कक्ष में जाएं। डॉक्टर को सूचित कर दिया गया है।",
      }
    },
    YELLOW: {
      color: 'bg-amber-500 border-amber-600 text-slate-950',
      badge: 'bg-tngov-darkblue text-white font-extrabold',
      icon: '⚠️',
      title: {
        ta: "முன்னுரிமை சிகிச்சை (YELLOW PRIORITY PATH)",
        en: "PRIORITY CLINICAL EVALUATION (YELLOW PRIORITY)",
        hi: "प्राथमिकता नैदानिक ​​मूल्यांकन",
      },
      action: {
        ta: "அரசு மருத்துவருடன் முன்னுரிமை வரிசையில் ஆலோசனை பெறவும்.",
        en: "Please wait in the Priority Queue for Duty Doctor consultation.",
        hi: "कृपया डॉक्टर परामर्श के लिए प्राथमिकता पंक्ति में प्रतीक्षा करें।",
      }
    },
    GREEN: {
      color: 'bg-tngov-green border-green-700 text-white',
      badge: 'bg-white text-tngov-green font-extrabold',
      icon: '✅',
      title: {
        ta: "சாதாரண சிகிச்சை பிரிவு (GREEN ROUTINE PATH)",
        en: "ROUTINE CONSULTATION (GREEN ROUTINE PATH)",
        hi: "सामान्य परामर्श",
      },
      action: {
        ta: "உங்கள் வரிசை எண் பதிவு செய்யப்பட்டுள்ளது. பொது பிரிவில் காத்திருக்கவும்.",
        en: "Your queue token is active. Please proceed to the routine OPD waiting room.",
        hi: "आपकी टोकन संख्या सक्रिय है। ओपीडी प्रतीक्षा कक्ष में जाएं।",
      }
    }
  };

  const currentConfig = riskConfig[riskLevel] || riskConfig.GREEN;
  const title = currentConfig.title[language] || currentConfig.title.ta;
  const action = currentConfig.action[language] || currentConfig.action.ta;

  // Build the spoken text combining risk level + action
  const spokenText = `${title}. ${action}`;

  // Speak on mount via useVoiceAnnounce
  const { isSpeaking, replay } = useVoiceAnnounce({
    text: spokenText,
    language,
    enabled: true,
  });

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden">
        {/* Color-Coded Triage Header Banner */}
        <div className={`p-6 border-b-4 ${currentConfig.color} flex items-center justify-between`}>
          <div className="flex items-center space-x-3">
            <span className="text-4xl">{currentConfig.icon}</span>
            <div>
              <span className={`px-3 py-1 text-xs rounded-full uppercase tracking-wider ${currentConfig.badge}`}>
                RISK LEVEL: {riskLevel}
              </span>
              <h2 className="text-xl md:text-2xl font-extrabold mt-1">
                {title}
              </h2>
            </div>
          </div>
          {/* Replay TTS button */}
          <button
            type="button"
            onClick={replay}
            className="p-2 rounded-full bg-white/20 hover:bg-white/30 transition-all"
            title="Replay voice"
          >
            <span className={`text-2xl ${isSpeaking ? 'animate-pulse' : ''}`}>🔊</span>
          </button>
        </div>

        {/* Triage Details Body */}
        <div className="p-6 md:p-8 space-y-6">
          <div className="bg-slate-50 p-4 rounded-xl border border-slate-200">
            <h4 className="text-xs font-bold text-tngov-darkblue uppercase tracking-wider mb-2">
              பரிந்துரைக்கப்பட்ட நடவடிக்கை (Recommended Clinical Action):
            </h4>
            <p className="text-lg font-bold text-slate-800">
              {action}
            </p>
          </div>

          {triageResult?.recommended_action && (
            <div className="bg-amber-50 p-4 rounded-xl border border-amber-200">
              <span className="text-xs font-bold text-amber-800 uppercase block mb-1">
                மருத்துவ வழிகாட்டுதல் (Rule Engine Output):
              </span>
              <p className="text-sm font-semibold text-amber-900">
                {triageResult.recommended_action}
              </p>
            </div>
          )}

          <div className="grid grid-cols-2 gap-4 text-xs font-semibold text-slate-600 bg-slate-100 p-4 rounded-xl">
            <div>
              <span className="block text-slate-400 font-bold uppercase">Patient Name:</span>
              <span className="text-sm font-bold text-tngov-darkblue">{patient?.name || 'N/A'}</span>
            </div>
            <div>
              <span className="block text-slate-400 font-bold uppercase">Patient Token ID:</span>
              <span className="text-sm font-bold text-tngov-darkblue">#{patient?.id || 'N/A'}</span>
            </div>
          </div>

          <button
            onClick={onNext}
            className="w-full py-4 bg-tngov-blue hover:bg-tngov-darkblue text-white font-extrabold text-lg rounded-xl shadow-lg transition-all min-h-[52px]"
          >
            {language === 'ta'
              ? 'மருத்துவர் ஆலோசனைப் பக்கத்திற்குச் செல்க ➔'
              : 'Proceed to Telemedicine Wait Room ➔'}
          </button>
        </div>
      </div>
    </div>
  );
}
