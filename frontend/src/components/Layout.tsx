import { NavLink, Outlet } from 'react-router-dom'
import { useApp } from '../context/AppContext'

const LINKS = [['/dashboard', 'Dashboard'], ['/play', 'Play'], ['/analysis', 'Analysis'], ['/history', 'Game history'], ['/model', 'Model performance'], ['/settings', 'Settings'], ['/about', 'About']]

export function Logo() {
  return <span className="font-display text-xl font-extrabold tracking-tight text-white"><span className="mr-1.5 text-rose-500">♞</span>ChessMind<span className="text-cerulean-400"> AI</span></span>
}

export default function Layout() {
  const { username } = useApp()
  return (
    <div className="min-h-screen lg:flex">
      <aside className="border-b border-line bg-panel lg:sticky lg:top-0 lg:h-screen lg:w-60 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between px-5 py-4 lg:block"><NavLink to="/"><Logo /></NavLink><span className="muted lg:mt-1 lg:block">Signed in as {username}</span></div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:pb-0" aria-label="Main">
          {LINKS.map(([to, label]) => (
            <NavLink key={to} to={to} className={({ isActive }) => `whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition-colors ${isActive ? 'bg-rose-900 text-rose-300' : 'text-zinc-300 hover:bg-raised hover:text-white'}`}>{label}</NavLink>
          ))}
        </nav>
      </aside>
      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 lg:py-8"><div className="mx-auto max-w-6xl"><Outlet /></div></main>
    </div>
  )
}
