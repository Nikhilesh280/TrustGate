import { useEffect, useState } from 'react'
import { Volume2, VolumeX } from 'lucide-react'

export type SoundKind = 'nav' | 'primary' | 'danger' | 'toggle' | 'tap' | 'confirm' | 'copy'

let enabled = true
try {
  enabled = localStorage.getItem('trustgate.sound') !== 'muted'
} catch {
  /* Storage may be restricted. */
}

let context: AudioContext | undefined

function getAudio(): AudioContext | undefined {
  if (!enabled) return undefined
  try {
    context ??= new AudioContext()
    if (context.state === 'suspended') void context.resume().catch(() => {})
    return context
  } catch {
    return undefined
  }
}

function chirp(
  audio: AudioContext,
  type: OscillatorType,
  hzStart: number,
  hzEnd: number,
  duration: number,
  peak: number,
  delay = 0,
) {
  const start = audio.currentTime + delay
  const oscillator = audio.createOscillator()
  const gain = audio.createGain()
  oscillator.type = type
  oscillator.frequency.setValueAtTime(hzStart, start)
  oscillator.frequency.exponentialRampToValueAtTime(Math.max(40, hzEnd), start + duration)
  gain.gain.setValueAtTime(0.0001, start)
  gain.gain.exponentialRampToValueAtTime(peak, start + 0.004)
  gain.gain.exponentialRampToValueAtTime(0.0001, start + duration)
  oscillator.connect(gain).connect(audio.destination)
  oscillator.start(start)
  oscillator.stop(start + duration + 0.008)
}

export function playFeedback(kind: SoundKind) {
  const audio = getAudio()
  if (!audio) return
  try {
    switch (kind) {
      case 'primary':
        chirp(audio, 'triangle', 540, 820, 0.058, 0.042)
        chirp(audio, 'sine', 1080, 1320, 0.042, 0.018, 0.012)
        break
      case 'confirm':
        chirp(audio, 'sine', 587, 660, 0.075, 0.038)
        chirp(audio, 'triangle', 880, 988, 0.095, 0.032, 0.048)
        break
      case 'copy':
        chirp(audio, 'sine', 720, 960, 0.045, 0.032)
        chirp(audio, 'sine', 980, 1180, 0.04, 0.02, 0.032)
        break
      case 'danger':
        chirp(audio, 'triangle', 340, 210, 0.072, 0.042)
        break
      case 'nav':
        chirp(audio, 'sine', 740, 520, 0.048, 0.03)
        break
      case 'toggle':
        chirp(audio, 'triangle', 640, 860, 0.04, 0.032)
        break
      default:
        chirp(audio, 'triangle', 580, 380, 0.042, 0.034)
        chirp(audio, 'sine', 1160, 760, 0.025, 0.012)
        break
    }
  } catch {
    /* Actions remain usable on devices without Web Audio. */
  }
}

export function useClickFeedback() {
  useEffect(() => {
    const click = (event: MouseEvent) => {
      const target =
        event.target instanceof Element &&
        event.target.closest<HTMLElement>(
          'button,a[href],select,input,summary,textarea,[role="button"],[role="tab"]',
        )
      if (!target || target.matches(':disabled,[aria-disabled="true"],[data-sound-toggle]')) return
      if (target.matches('[data-sound="copy"]')) playFeedback('copy')
      else if (target.matches('.danger')) playFeedback('danger')
      else if (target.matches('.primary')) playFeedback('primary')
      else if (target.matches('input[type="checkbox"],input[type="radio"],[aria-pressed]'))
        playFeedback('toggle')
      else if (target.matches('a[href]')) playFeedback('nav')
      else playFeedback('tap')
    }
    const change = (event: Event) => {
      const target = event.target
      if (target instanceof HTMLSelectElement && !target.disabled) {
        playFeedback('toggle')
      }
    }
    document.addEventListener('click', click, true)
    document.addEventListener('change', change, true)
    return () => {
      document.removeEventListener('click', click, true)
      document.removeEventListener('change', change, true)
    }
  }, [])
}

export function SoundToggle() {
  const [on, setOn] = useState(enabled)
  return (
    <button
      data-sound-toggle
      className="icon-button sound-toggle"
      title={on ? 'Mute click sounds' : 'Enable click sounds'}
      aria-label="Click sounds"
      aria-pressed={on}
      onClick={() => {
        enabled = !enabled
        setOn(enabled)
        try {
          localStorage.setItem('trustgate.sound', enabled ? 'on' : 'muted')
        } catch {
          /* Optional persistence. */
        }
        if (enabled) playFeedback('confirm')
      }}
    >
      {on ? <Volume2 size={18} /> : <VolumeX size={18} />}
    </button>
  )
}
