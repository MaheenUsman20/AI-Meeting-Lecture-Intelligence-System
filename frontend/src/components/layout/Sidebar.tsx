import GraphicEqOutlinedIcon from '@mui/icons-material/GraphicEqOutlined'
import InsightsOutlinedIcon from '@mui/icons-material/InsightsOutlined'
import LibraryBooksOutlinedIcon from '@mui/icons-material/LibraryBooksOutlined'
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined'
import SettingsOutlinedIcon from '@mui/icons-material/SettingsOutlined'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import DashboardOutlinedIcon from '@mui/icons-material/DashboardOutlined'
import { Box, Drawer, List, ListItemButton, ListItemIcon, ListItemText, Typography } from '@mui/material'
import type { ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Logo } from '../brand/Logo.tsx'

const drawerWidth = 248

const items: { label: string; to: string; icon: ReactNode }[] = [
  { label: 'Dashboard', to: '/app', icon: <DashboardOutlinedIcon fontSize="small" /> },
  { label: 'My Recordings', to: '/app/recordings', icon: <LibraryBooksOutlinedIcon fontSize="small" /> },
  { label: 'Upload', to: '/app/upload', icon: <UploadFileOutlinedIcon fontSize="small" /> },
  { label: 'Search', to: '/app/search', icon: <SearchOutlinedIcon fontSize="small" /> },
  { label: 'AI Assistant', to: '/app/assistant', icon: <GraphicEqOutlinedIcon fontSize="small" /> },
  { label: 'Analytics', to: '/app/analytics', icon: <InsightsOutlinedIcon fontSize="small" /> },
  { label: 'Settings', to: '/app/settings', icon: <SettingsOutlinedIcon fontSize="small" /> },
]

function isActive(pathname: string, to: string) {
  if (to === '/app') return pathname === '/app'
  return pathname === to || pathname.startsWith(`${to}/`)
}

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const location = useLocation()
  const navigate = useNavigate()

  const content = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', px: 1.5, py: 2 }}>
      <Box sx={{ px: 1, pb: 2 }}>
        <Logo />
      </Box>
      <List sx={{ flex: 1 }}>
        {items.map((item) => {
          const selected = isActive(location.pathname, item.to)
          return (
            <ListItemButton
              key={item.to}
              selected={selected}
              onClick={() => {
                navigate(item.to)
                onClose()
              }}
              sx={{
                borderRadius: 2,
                mb: 0.5,
                '&.Mui-selected': {
                  bgcolor: 'action.selected',
                },
              }}
            >
              <ListItemIcon sx={{ minWidth: 36, color: selected ? 'primary.main' : 'text.secondary' }}>{item.icon}</ListItemIcon>
              <ListItemText
                primary={item.label}
                sx={{ '& .MuiListItemText-primary': { fontWeight: selected ? 600 : 500, fontSize: 15 } }}
              />
            </ListItemButton>
          )
        })}
      </List>
      <Typography variant="caption" color="text.secondary" sx={{ px: 1.5, pb: 1 }}>
        Recordings stay private to your account.
      </Typography>
    </Box>
  )

  return (
    <>
      <Drawer
        variant="temporary"
        open={open}
        onClose={onClose}
        ModalProps={{ keepMounted: true }}
        sx={{ display: { md: 'none' }, '& .MuiDrawer-paper': { width: drawerWidth, boxSizing: 'border-box' } }}
      >
        {content}
      </Drawer>
      <Drawer
        variant="permanent"
        sx={{
          display: { xs: 'none', md: 'block' },
          width: drawerWidth,
          flexShrink: 0,
          '& .MuiDrawer-paper': { width: drawerWidth, boxSizing: 'border-box', borderRight: 1, borderColor: 'divider' },
        }}
        open
      >
        {content}
      </Drawer>
    </>
  )
}
