import DarkModeOutlinedIcon from '@mui/icons-material/DarkModeOutlined'
import LightModeOutlinedIcon from '@mui/icons-material/LightModeOutlined'
import MenuIcon from '@mui/icons-material/Menu'
import { Avatar, Box, IconButton, Menu, MenuItem, Toolbar } from '@mui/material'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from '../../app/hooks.ts'
import { logout } from '../../features/auth/authSlice.ts'
import { themeModeSet } from '../../features/ui/uiSlice.ts'

export function TopBar({ onMenu }: { onMenu: () => void }) {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const user = useAppSelector((state) => state.auth.user)
  const mode = useAppSelector((state) => state.ui.mode)
  const [anchor, setAnchor] = useState<HTMLElement | null>(null)
  const initial = user?.full_name?.charAt(0).toUpperCase() ?? 'M'

  return (
    <Toolbar sx={{ borderBottom: 1, borderColor: 'divider', minHeight: 68 }}>
      <IconButton onClick={onMenu} sx={{ display: { md: 'none' } }} aria-label="Open navigation">
        <MenuIcon />
      </IconButton>
      <Box sx={{ flex: 1 }} />
      <IconButton
        aria-label={mode === 'light' ? 'Switch to dark theme' : 'Switch to light theme'}
        onClick={() => dispatch(themeModeSet(mode === 'light' ? 'dark' : 'light'))}
      >
        {mode === 'light' ? <DarkModeOutlinedIcon /> : <LightModeOutlinedIcon />}
      </IconButton>
      <IconButton onClick={(event) => setAnchor(event.currentTarget)} aria-label="Account menu">
        <Avatar sx={{ width: 34, height: 34, bgcolor: 'primary.main', color: mode === 'light' ? '#F3F0E8' : '#15202B', fontSize: 14 }}>
          {initial}
        </Avatar>
      </IconButton>
      <Menu anchorEl={anchor} open={Boolean(anchor)} onClose={() => setAnchor(null)}>
        <MenuItem disabled>{user?.email}</MenuItem>
        <MenuItem
          onClick={() => {
            setAnchor(null)
            navigate('/app/profile')
          }}
        >
          Profile
        </MenuItem>
        <MenuItem
          onClick={() => {
            setAnchor(null)
            navigate('/app/settings')
          }}
        >
          Settings
        </MenuItem>
        <MenuItem
          onClick={() => {
            setAnchor(null)
            void dispatch(logout()).then(() => navigate('/login'))
          }}
        >
          Log out
        </MenuItem>
      </Menu>
    </Toolbar>
  )
}
