/**
 * useVoiceAnnounce — Reusable TTS playback hook.
 *
 * Calls POST /voice/speak with { text, language } to generate an audio URL,
 * then auto-plays it. Exposes { isSpeaking, replay() } for UI integration.
 *
 * Handles browser autoplay restrictions gracefully — if autoplay is blocked,
 * the audio is queued for the next user gesture via the replay() function.
 */
import { useState, useRef, useEffect, useCallback } from 'react';

/**
 * @param {object} options
 * @param {string} options.text     — text to speak
 * @param {string} options.language — 'ta' | 'hi' | 'en'
 * @param {boolean} options.enabled — set false to suppress playback (default true)
 */
export default function useVoiceAnnounce({ text = '', language = 'ta', enabled = true } = {}) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [audioUrl, setAudioUrl] = useState('');
  const [ready, setReady] = useState(false);
  const audioRef = useRef(null);
  const lastTextRef = useRef('');

  // Create persistent audio element
  useEffect(() => {
    const audio = new Audio();
    audio.addEventListener('playing', () => setIsSpeaking(true));
    audio.addEventListener('ended', () => setIsSpeaking(false));
    audio.addEventListener('pause', () => setIsSpeaking(false));
    audio.addEventListener('error', () => setIsSpeaking(false));
    audioRef.current = audio;

    return () => {
      audio.pause();
      audio.removeEventListener('playing', () => {});
      audio.removeEventListener('ended', () => {});
      audio.removeEventListener('pause', () => {});
      audio.removeEventListener('error', () => {});
      audioRef.current = null;
    };
  }, []);

  // Fetch TTS audio URL when text changes
  useEffect(() => {
    if (!enabled || !text || !text.trim() || text === lastTextRef.current) return;
    lastTextRef.current = text;

    let cancelled = false;

    const fetchAndPlay = async () => {
      try {
        const res = await fetch('/voice/speak', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text, language }),
        });

        if (!res.ok || cancelled) return;

        const data = await res.json();
        if (cancelled || !data.audio_url) return;

        setAudioUrl(data.audio_url);
        setReady(true);

        // Auto-play
        if (audioRef.current) {
          audioRef.current.src = data.audio_url;
          audioRef.current.play().catch((err) => {
            // Autoplay blocked — user must tap replay
            console.log('[useVoiceAnnounce] Autoplay blocked:', err.message);
          });
        }
      } catch (err) {
        console.warn('[useVoiceAnnounce] TTS fetch failed:', err);
      }
    };

    fetchAndPlay();
    return () => { cancelled = true; };
  }, [text, language, enabled]);

  const replay = useCallback(() => {
    if (audioRef.current && audioUrl) {
      audioRef.current.currentTime = 0;
      audioRef.current.play().catch((err) => {
        console.warn('[useVoiceAnnounce] Replay blocked:', err.message);
      });
    }
  }, [audioUrl]);

  const speak = useCallback(async (newText, newLang) => {
    const tLang = newLang || language;
    if (!newText || !newText.trim()) return;

    try {
      const res = await fetch('/voice/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: newText, language: tLang }),
      });

      if (!res.ok) return;
      const data = await res.json();
      if (!data.audio_url) return;

      setAudioUrl(data.audio_url);
      setReady(true);

      if (audioRef.current) {
        audioRef.current.src = data.audio_url;
        await audioRef.current.play().catch((err) => {
          console.log('[useVoiceAnnounce] Play blocked:', err.message);
        });
      }
    } catch (err) {
      console.warn('[useVoiceAnnounce] speak() failed:', err);
    }
  }, [language]);

  return {
    isSpeaking,
    audioUrl,
    ready,
    replay,
    speak,   // imperative: speak(text, language?) for on-demand TTS
  };
}
