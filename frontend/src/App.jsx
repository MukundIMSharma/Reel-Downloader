import { useState } from 'react'
import { AlertCircle, Camera, CheckCircle2, Download, LoaderCircle, Music2, Play, ShieldCheck } from 'lucide-react'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
const INSTAGRAM_REEL = /^https?:\/\/(www\.|m\.)?instagram\.com\/(reel|reels|p|tv)\/[A-Za-z0-9_-]+\/?(?:[?#].*)?$/i
const YOUTUBE_VIDEO = /^https?:\/\/(?:www\.|m\.|music\.)?(?:youtube\.com\/(?:watch\?(?:[^#]*&)?v=|shorts\/|live\/|embed\/)|youtu\.be\/)[A-Za-z0-9_-]{6,64}(?:[&#/?].*)?$/i

const PLATFORMS = {
  instagram: {
    title: 'Instagram Reel Downloader',
    description: "Download public Instagram Reels you're authorized to save, as crisp MP4 video or high-quality MP3 audio.",
    fieldLabel: 'Instagram Reel URL',
    placeholder: 'https://www.instagram.com/reel/...',
    pattern: INSTAGRAM_REEL,
    invalid: 'Enter a valid public Instagram Reel URL.',
    mediaName: 'Reel',
  },
  youtube: {
    title: 'YouTube Video Downloader',
    description: "Download public YouTube videos you're authorized to save, as MP4 video or high-quality MP3 audio.",
    fieldLabel: 'YouTube Video URL',
    placeholder: 'https://www.youtube.com/watch?v=...',
    pattern: YOUTUBE_VIDEO,
    invalid: 'Enter a valid public YouTube video or Shorts URL.',
    mediaName: 'video',
  },
}

function getFilename(response, format) {
  const disposition = response.headers.get('content-disposition') || ''
  const encoded = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  const regular = disposition.match(/filename="?([^";]+)"?/i)
  return decodeURIComponent(encoded?.[1] || regular?.[1] || (format === 'mp4' ? 'video.mp4' : 'audio.mp3'))
}

async function readError(response) {
  try {
    const body = await response.json()
    return body.error || body.detail || 'Unable to download this media.'
  } catch {
    return 'Unable to download this media. The service may be temporarily unavailable.'
  }
}

export default function App() {
  const [platform, setPlatform] = useState('instagram')
  const [url, setUrl] = useState('')
  const [status, setStatus] = useState('IDLE')
  const [format, setFormat] = useState(null)
  const [error, setError] = useState('')
  const busy = ['VALIDATING', 'DOWNLOADING', 'PROCESSING'].includes(status)
  const selectedPlatform = PLATFORMS[platform]

  function selectPlatform(nextPlatform) {
    if (busy || nextPlatform === platform) return
    setPlatform(nextPlatform)
    setUrl('')
    setStatus('IDLE')
    setError('')
    setFormat(null)
  }

  async function handleDownload(selectedFormat) {
    setError('')
    setFormat(selectedFormat)
    setStatus('VALIDATING')
    if (!selectedPlatform.pattern.test(url.trim())) {
      setError(selectedPlatform.invalid)
      setStatus('ERROR')
      return
    }

    try {
      setStatus('DOWNLOADING')
      const response = await fetch(`${API_BASE}/api/download`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: url.trim(), format: selectedFormat }),
      })
      if (!response.ok) throw new Error(await readError(response))
      setStatus('PROCESSING')
      const blob = await response.blob()
      const objectUrl = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = getFilename(response, selectedFormat)
      document.body.appendChild(anchor)
      anchor.click()
      anchor.remove()
      URL.revokeObjectURL(objectUrl)
      setStatus('SUCCESS')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'An unexpected error occurred.')
      setStatus('ERROR')
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-12 text-zinc-100">
      <div className="orb -left-40 -top-48 bg-fuchsia-700" />
      <div className="orb -bottom-52 -right-32 bg-violet-700" />
      <section className="relative w-full max-w-2xl">
        <div className="mb-7 text-center">
          <div className="mx-auto mb-5 inline-flex rounded-2xl border border-white/10 bg-white/5 p-1 shadow-glow" role="group" aria-label="Select download platform">
            <button type="button" onClick={() => selectPlatform('instagram')} disabled={busy} aria-pressed={platform === 'instagram'} aria-label="Use Instagram downloader" title="Instagram" className={`platform-toggle ${platform === 'instagram' ? 'platform-toggle-active' : ''}`}>
              <Camera aria-hidden="true" />
            </button>
            <button type="button" onClick={() => selectPlatform('youtube')} disabled={busy} aria-pressed={platform === 'youtube'} aria-label="Use YouTube downloader" title="YouTube" className={`platform-toggle ${platform === 'youtube' ? 'platform-toggle-active-youtube' : ''}`}>
              <Play aria-hidden="true" />
            </button>
          </div>
          <h1 className="text-3xl font-bold tracking-tight sm:text-5xl">{selectedPlatform.title}</h1>
          <p className="mx-auto mt-4 max-w-lg text-sm leading-6 text-zinc-400 sm:text-base">{selectedPlatform.description}</p>
        </div>

        <div className="rounded-3xl border border-white/10 bg-zinc-900/75 p-5 shadow-2xl backdrop-blur-xl sm:p-8">
          <label htmlFor="media-url" className="mb-2 block text-sm font-medium text-zinc-300">{selectedPlatform.fieldLabel}</label>
          <input
            id="media-url"
            type="url"
            value={url}
            onChange={(event) => { setUrl(event.target.value); if (status !== 'IDLE') setStatus('IDLE') }}
            onKeyDown={(event) => { if (event.key === 'Enter' && !busy) handleDownload('mp4') }}
            disabled={busy}
            placeholder={selectedPlatform.placeholder}
            autoComplete="url"
            className="w-full rounded-xl border border-white/10 bg-black/30 px-4 py-4 text-sm text-white outline-none transition placeholder:text-zinc-600 focus:border-fuchsia-500/60 focus:ring-4 focus:ring-fuchsia-500/10 disabled:opacity-60"
          />

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <button className="download-button bg-gradient-to-r from-fuchsia-600 to-violet-600" disabled={busy || !url.trim()} onClick={() => handleDownload('mp4')}>
              {busy && format === 'mp4' ? <LoaderCircle className="animate-spin" /> : <Download />} Download MP4
            </button>
            <button className="download-button border border-white/10 bg-white/5 hover:bg-white/10" disabled={busy || !url.trim()} onClick={() => handleDownload('mp3')}>
              {busy && format === 'mp3' ? <LoaderCircle className="animate-spin" /> : <Music2 />} Download MP3
            </button>
          </div>

          {busy && (
            <div className="mt-5 flex items-center gap-3 rounded-xl border border-violet-500/20 bg-violet-500/10 px-4 py-3 text-sm text-violet-200" role="status">
              <LoaderCircle className="h-5 w-5 animate-spin" />
              <span>{status === 'VALIDATING' ? 'Validating URL...' : status === 'DOWNLOADING' ? `Downloading ${selectedPlatform.mediaName}...` : 'Preparing your file...'}</span>
            </div>
          )}
          {status === 'ERROR' && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-200" role="alert"><AlertCircle className="mt-0.5 h-5 w-5 shrink-0" /><span>{error}</span></div>
          )}
          {status === 'SUCCESS' && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200" role="status"><CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0" /><span><strong className="block">Download completed</strong>Your {format?.toUpperCase()} file is ready.</span></div>
          )}

          <div className="mt-6 flex items-start gap-3 border-t border-white/10 pt-5 text-xs leading-5 text-zinc-500">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-zinc-400" />
            <p>Only download public content you own or have permission to use. Files are processed temporarily and are not stored.</p>
          </div>
        </div>
      </section>
    </main>
  )
}
