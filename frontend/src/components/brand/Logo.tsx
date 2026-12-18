import { Box, Typography } from '@mui/material'

export function Logo({
  height = 32,
  wordmark = true,
  tone = 'default',
}: {
  height?: number
  wordmark?: boolean
  tone?: 'default' | 'inverse'
}) {
  const mark = tone === 'inverse' ? '#F4F0E6' : '#1E3A5F'
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25, minWidth: 0 }}>
      <svg width={height} height={height} viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="9" fill={mark} />
        <path d="M8 21.5v-7M12 23V10M16 25V7M20 23V10M24 21.5v-7" stroke="#E4C98A" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      {wordmark ? (
        <Typography
          sx={{
            fontFamily: '"Fraunces", Georgia, serif',
            fontWeight: 560,
            fontSize: height > 28 ? 20 : 16,
            lineHeight: 1,
            color: tone === 'inverse' ? '#F4F0E6' : 'text.primary',
          }}
        >
          MindScribe
        </Typography>
      ) : null}
    </Box>
  )
}
