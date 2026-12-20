import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import About from './pages/About'
import Analysis from './pages/Analysis'
import Dashboard from './pages/Dashboard'
import GameReviewPage from './pages/GameReviewPage'
import History from './pages/History'
import Landing from './pages/Landing'
import ModelPerformance from './pages/ModelPerformance'
import Play from './pages/Play'
import Settings from './pages/Settings'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route element={<Layout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/play" element={<Play />} />
        <Route path="/analysis" element={<Analysis />} />
        <Route path="/history" element={<History />} />
        <Route path="/history/:id" element={<GameReviewPage />} />
        <Route path="/model" element={<ModelPerformance />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/about" element={<About />} />
      </Route>
    </Routes>
  )
}
