import React, { useState, useRef, useEffect } from 'react';

export default function VoiceConversation({ language, patient, onTriageComplete }) {
  const [isRecording, setIsRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [askedQuestionIds, setAskedQuestionIds] = useState([]);
  const [audioUrl, setAudioUrl] = useState('');
  const [useTextFallback, setUseTextFallback] = useState(false);
  const [textInput, setTextInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');

  const audioRef = useRef(null);
  const recognitionRef = useRef(null);

  const texts = {
    ta: {
      initialPrompt: "வணக்கம்! உங்கள் உடல்நலப் பிரச்சனைகளை (உதாரணம்: காய்ச்சல், இருமல், தலைவலி) மைக்கை அமுக்கி பேசவும்.",
      speakNow: "இப்போது பேசுங்கள்... (கேட்கிறது 🎙️)",
      recordingFinished: "பேச்சு பெறப்பட்டது. பகுப்பாய்வு செய்யப்படுகிறது...",
      listenQuestion: "அடுத்த கேள்வி (கேட்கிறதா):",
      micBtn: "பேச மைக்கை அமுக்கவும்",
      textFallbackBtn: "♿ தட்டச்சு மூலம் எழுத கிளிக் செய்யவும் (Text Fallback)",
      voiceModeBtn: "🎙️ குரல் வழி உரையாடலுக்கு மாறவும் (Voice Mode)",
      sendText: "அனுப்புக ➔",
      finishTriage: "அனைத்து விவரங்களும் முடிந்தது. பரிசோதனை முடிவை பெற கிளிக் செய்யவும் ➔",
    },
    en: {
      initialPrompt: "Hello! Please tap the microphone and speak your symptoms (e.g. fever, chest pain, cough).",
      speakNow: "Listening... Please speak now 🎙️",
      recordingFinished: "Voice captured. Processing AI STT...",
      listenQuestion: "AI Dynamic Follow-up Question:",
      micBtn: "Tap Microphone to Speak",
      textFallbackBtn: "♿ Switch to Manual Text Input (Accessibility Fallback)",
      voiceModeBtn: "🎙️ Switch Back to Voice Mode",
      sendText: "Submit Symptoms ➔",
      finishTriage: "Symptoms Complete. Generate Clinical Triage Result ➔",
    },
    hi: {
      initialPrompt: "नमस्ते! अपने लक्षण (जैसे बुखार, खांसी) बोलने के लिए माइक पर टैप करें।",
      speakNow: "सुन रहा हूँ... बोलिए 🎙️",
      recordingFinished: "आवाज़ रिकॉर्ड हो गई। विश्लेषण हो रहा है...",
      listenQuestion: "अगला प्रश्न:",
      micBtn: "बोलने के लिए माइक दबाएं",
      textFallbackBtn: "♿ टेक्स्ट इनपुट पर स्विच करें",
      voiceModeBtn: "🎙️ वॉयस मोड पर वापस जाएं",
      sendText: "सबमिट करें ➔",
      finishTriage: "तपास परिणाम देखें ➔",
    }
  };

  const t = texts[language] || texts.ta;

  // Initialize SpeechRecognition if available in browser
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = language === 'ta' ? 'ta-IN' : language === 'hi' ? 'hi-IN' : 'en-IN';

      recognition.onstart = () => {
        setIsRecording(true);
        setStatusMessage(t.speakNow);
      };

      recognition.onresult = (event) => {
        const spokenText = event.results[0][0].transcript;
        setTranscript(spokenText);
        handleSymptomSubmit(spokenText);
      };

      recognition.onerror = (event) => {
        console.warn("Speech recognition error:", event.error);
        setIsRecording(false);
        setStatusMessage(language === 'ta' ? "குரல் அறியப்படவில்லை. மீண்டும் முயற்சிக்கவும்." : "Voice not detected. Try again or use text fallback.");
      };

      recognition.onend = () => {
        setIsRecording(false);
      };

      recognitionRef.current = recognition;
    }
  }, [language]);

  const handleMicClick = () => {
    if (isRecording) {
      if (recognitionRef.current) recognitionRef.current.stop();
      setIsRecording(false);
    } else {
      setTranscript('');
      if (recognitionRef.current) {
        try {
          recognitionRef.current.start();
        } catch (e) {
          // Restart recognition if already running
          recognitionRef.current.stop();
          recognitionRef.current.start();
        }
      } else {
        // Fallback simulate voice intake via prompt if Web Speech API unavailable
        const dummyInput = prompt(
          language === 'ta'
            ? "குரல் தட்டச்சு பெறப்படுகிறது (உரையை உள்ளிடவும்):"
            : "Enter spoken symptom text:"
        );
        if (dummyInput) {
          setTranscript(dummyInput);
          handleSymptomSubmit(dummyInput);
        }
      }
    }
  };

  const handleSymptomSubmit = async (symptomText) => {
    if (!symptomText || !patient?.id) return;
    setLoading(true);
    setStatusMessage(t.recordingFinished);

    try {
      // Create text/voice intake record
      const res = await fetch('/symptoms/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          patient_id: patient.id,
          symptom_text: symptomText,
          language: language
        })
      });

      if (!res.ok) throw new Error('Failed to record symptoms');
      await res.json();

      // Fetch dynamic follow-up question
      const nextQRes = await fetch(`/symptoms/${patient.id}/next-question`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          asked_question_ids: askedQuestionIds,
          language: language
        })
      });

      if (nextQRes.ok) {
        const nextQData = await nextQRes.json();
        setCurrentQuestion(nextQData);
        if (nextQData.question_id && nextQData.question_id !== 'complete') {
          setAskedQuestionIds(prev => [...prev, nextQData.question_id]);
        }
        if (nextQData.audio_url) {
          setAudioUrl(nextQData.audio_url);
          // Play TTS audio
          if (audioRef.current) {
            audioRef.current.src = nextQData.audio_url;
            audioRef.current.play().catch(err => console.log("Audio autoplay notice:", err));
          }
        }
      }
      setStatusMessage('');
    } catch (err) {
      console.error(err);
      setStatusMessage("Error sending symptoms");
    } finally {
      setLoading(false);
    }
  };

  const handleManualSend = (e) => {
    e.preventDefault();
    if (!textInput.trim()) return;
    setTranscript(textInput);
    handleSymptomSubmit(textInput);
    setTextInput('');
  };

  const handleCompleteTriage = async () => {
    if (!patient?.id) return;
    setLoading(true);
    try {
      const res = await fetch('/triage/assess', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ patient_id: patient.id })
      });
      if (res.ok) {
        const triageResult = await res.json();
        onTriageComplete(triageResult);
      }
    } catch (e) {
      console.error("Triage Error:", e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8 text-center">
        {/* Top Header */}
        <div className="inline-block bg-tngov-lightgreen text-tngov-green p-3 rounded-full mb-3">
          <span className="text-3xl">🎙️</span>
        </div>
        <h2 className="text-2xl md:text-3xl font-extrabold text-tngov-darkblue mb-2">
          குரல் மூலம் அறிகுறிகளைக் கூறவும்
        </h2>
        <p className="text-slate-600 text-sm md:text-base font-medium mb-6">
          {currentQuestion?.question || t.initialPrompt}
        </p>

        {/* AI Audio Player for Spoken Question */}
        {currentQuestion?.question && (
          <div className="bg-tngov-lightblue border border-tngov-blue p-4 rounded-xl mb-6 text-left flex flex-col sm:flex-row items-center justify-between gap-3">
            <div>
              <span className="text-xs font-bold text-tngov-blue uppercase tracking-wider block">
                {t.listenQuestion}
              </span>
              <p className="text-lg font-bold text-tngov-darkblue mt-1">
                "{currentQuestion.question}"
              </p>
            </div>
            {audioUrl && (
              <audio
                ref={audioRef}
                controls
                autoPlay
                src={audioUrl}
                className="h-10 w-full sm:w-48"
              />
            )}
          </div>
        )}

        {/* Live Status Message */}
        {statusMessage && (
          <div className="mb-4 text-sm font-extrabold text-tngov-green animate-pulse">
            {statusMessage}
          </div>
        )}

        {/* Big Interactive Microphone Button */}
        {!useTextFallback ? (
          <div className="my-8 flex flex-col items-center justify-center">
            <button
              onClick={handleMicClick}
              disabled={loading}
              className={`w-36 h-36 rounded-full flex flex-col items-center justify-center text-white transition-all transform active:scale-95 shadow-2xl ${
                isRecording
                  ? 'bg-tngov-red mic-pulse scale-110'
                  : 'bg-tngov-green hover:bg-green-700 hover:scale-105'
              }`}
            >
              <span className="text-5xl mb-1">{isRecording ? '🛑' : '🎙️'}</span>
              <span className="text-xs font-extrabold tracking-wider uppercase">
                {isRecording ? 'நிறுத்து' : 'பேசுக'}
              </span>
            </button>
            <p className="text-xs text-slate-500 font-bold mt-4 uppercase tracking-wider">
              {isRecording ? t.speakNow : t.micBtn}
            </p>
          </div>
        ) : (
          /* Manual Text Fallback Form */
          <form onSubmit={handleManualSend} className="my-6 space-y-3">
            <textarea
              rows="3"
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="அறிகுறிகளை இங்கு தட்டச்சு செய்யவும்... (e.g. severe headache and fever)"
              className="w-full p-4 rounded-xl border-2 border-slate-300 focus:border-tngov-blue text-lg"
            />
            <button
              type="submit"
              disabled={loading || !textInput.trim()}
              className="w-full py-3 bg-tngov-blue hover:bg-tngov-darkblue text-white font-bold text-lg rounded-xl shadow"
            >
              {t.sendText}
            </button>
          </form>
        )}

        {/* Live Patient Transcribed Caption */}
        {transcript && (
          <div className="my-4 p-4 bg-slate-50 border border-slate-200 rounded-xl text-left">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-1">
              உங்கள் பேச்சு (Transcribed Caption):
            </span>
            <p className="text-lg font-bold text-slate-800 italic">
              "{transcript}"
            </p>
          </div>
        )}

        {/* Toggle Mode & Action Footer */}
        <div className="mt-8 pt-6 border-t border-slate-200 flex flex-col sm:flex-row justify-between items-center gap-4">
          <button
            type="button"
            onClick={() => setUseTextFallback(!useTextFallback)}
            className="text-xs font-bold text-tngov-blue hover:underline"
          >
            {useTextFallback ? t.voiceModeBtn : t.textFallbackBtn}
          </button>

          <button
            onClick={handleCompleteTriage}
            disabled={loading}
            className="w-full sm:w-auto px-8 py-3.5 bg-tngov-gold hover:bg-amber-500 text-tngov-darkblue font-extrabold text-lg rounded-xl shadow-md min-h-[48px]"
          >
            {loading ? "பரிசீலிக்கப்படுகிறது..." : t.finishTriage}
          </button>
        </div>
      </div>
    </div>
  );
}
