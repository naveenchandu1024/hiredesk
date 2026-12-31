import React, { useState, useEffect } from "react"
import { CssBaseline } from "@mui/material"
import { ThemeProvider, createTheme } from "@mui/material/styles"
import LoginPage from "./pages/LoginPage"
import AppShell from "./components/AppShell"

const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#141414" },
    secondary: { main: "#ff8a3d" },
    background: { default: "#efece6", paper: "#f5f3ef" },
    text: { primary: "#141414", secondary: "rgba(20,20,20,.5)" },
    success: { main: "#3d9970" },
    warning: { main: "#ffb347" },
    error: { main: "#ff5a5f" },
  },
  typography: {
    fontFamily: "'Schibsted Grotesk', 'Helvetica Neue', Arial, sans-serif",
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: { body: { backgroundColor: "#efece6" } },
    },
    MuiCard: {
      styleOverrides: {
        root: { borderRadius: "3px", backgroundColor: "#f5f3ef", border: "1px solid rgba(20,20,20,.18)", boxShadow: "none" },
      },
    },
    MuiButton: {
      styleOverrides: {
        contained: { borderRadius: "3px", fontWeight: 600, textTransform: "uppercase" },
        outlined: { borderRadius: "3px" },
      },
    },
    MuiPaper: {
      styleOverrides: { root: { backgroundColor: "#f5f3ef", backgroundImage: "none" } },
    },
    MuiTableCell: {
      styleOverrides: { root: { borderColor: "rgba(20,20,20,.08)" } },
    },
    MuiDrawer: {
      styleOverrides: { paper: { backgroundImage: "none" } },
    },
  },
})

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false)
  const [user, setUser] = useState<any>(null)

  useEffect(() => {
    try {
      const saved = localStorage.getItem("user")
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed && parsed.username) {
          setUser(parsed)
          setIsLoggedIn(true)
        }
      }
    } catch { /* ignore corrupted storage */ }
  }, [])

  const handleLogin = (userData: any) => { setUser(userData); setIsLoggedIn(true) }
  const handleLogout = () => {
    localStorage.removeItem("user")
    localStorage.removeItem("token")
    setIsLoggedIn(false)
    setUser(null)
  }

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      {!isLoggedIn || !user
        ? <LoginPage onLoginSuccess={handleLogin} />
        : <AppShell user={user} onLogout={handleLogout} />
      }
    </ThemeProvider>
  )
}

export default App
