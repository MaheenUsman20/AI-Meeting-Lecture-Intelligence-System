import { Box } from '@mui/material'
import { useEffect, useRef } from 'react'

export function RecordingPlayer({
  src,
  mimeType,
  seekTo,
}: {
  src: string
  mimeType: string
  seekTo?: { time: number; nonce: number } | null
}) {
  const ref = useRef<HTMLAudioElement | HTMLVideoElement | null>(null)

  useEffect(() => {
    if (!seekTo || !ref.current) return
    ref.current.currentTime = seekTo.time
    void ref.current.play().catch(() => undefined)
  }, [seekTo])

  if (mimeType.startsWith('video/')) {
    return (
      <Box
        component="video"
        ref={ref}
        src={src}
        controls
        sx={{ width: '100%', borderRadius: 2, bgcolor: '#0E141C', maxHeight: 420 }}
      />
    )
  }
  return <Box component="audio" ref={ref} src={src} controls sx={{ width: '100%' }} />
}
