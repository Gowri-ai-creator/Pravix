import React, { useState } from 'react';
import Header from './components/Header';
import LanguageSelect from './components/LanguageSelect';
import PatientEntry from './components/PatientEntry';
import ConsentScreen from './components/ConsentScreen';
import VitalsEntry from './components/VitalsEntry';
import VoiceConversation from './components/VoiceConversation';
import TriageResult from './components/TriageResult';
import TelemedicineWait from './components/TelemedicineWait';

export default function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [language, setLanguage] = useState('ta');
  const [patient, setPatient] = useState(null);
  const [vitals, setVitals] = useState(null);
  const [triageResult, setTriageResult] = useState(null);

  const handleReset = () => {
    setCurrentStep(1);
    setPatient(null);
    setVitals(null);
    setTriageResult(null);
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-100 font-tamil">
      <Header
        currentStep={currentStep}
        language={language}
        setLanguage={setLanguage}
      />

      <main className="flex-1 max-w-6xl w-full mx-auto p-4">
        {currentStep === 1 && (
          <LanguageSelect
            language={language}
            setLanguage={setLanguage}
            onNext={() => setCurrentStep(2)}
          />
        )}

        {currentStep === 2 && (
          <PatientEntry
            language={language}
            patient={patient}
            setPatient={setPatient}
            onNext={() => setCurrentStep(3)}
          />
        )}

        {currentStep === 3 && (
          <ConsentScreen
            language={language}
            patient={patient}
            onNext={() => setCurrentStep(4)}
          />
        )}

        {currentStep === 4 && (
          <VitalsEntry
            language={language}
            patient={patient}
            setVitals={setVitals}
            onNext={() => setCurrentStep(5)}
          />
        )}

        {currentStep === 5 && (
          <VoiceConversation
            language={language}
            patient={patient}
            onTriageComplete={(result) => {
              setTriageResult(result);
              setCurrentStep(6);
            }}
          />
        )}

        {currentStep === 6 && (
          <TriageResult
            language={language}
            patient={patient}
            triageResult={triageResult}
            onNext={() => setCurrentStep(7)}
          />
        )}

        {currentStep === 7 && (
          <TelemedicineWait
            language={language}
            patient={patient}
            onReset={handleReset}
          />
        )}
      </main>

      <footer className="bg-tngov-darkblue text-slate-300 text-xs py-4 px-4 text-center border-t border-tngov-gold">
        <p className="font-semibold">
          © 2026 தமிழ்நாடு அரசு — மக்கள் நல்வாழ்வுத் துறை | PRAVIX Healthcare System (Voice-First Clinical Triage)
        </p>
      </footer>
    </div>
  );
}
