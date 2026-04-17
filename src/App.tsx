/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import {
  Home,
  LayoutGrid,
  User,
  ListMusic,
  ChevronDown,
  Search,
  Play,
  ChevronLeft,
  ChevronRight,
  SkipBack,
  SkipForward,
  Heart,
  Shuffle,
  Repeat,
  Volume2,
  ChevronUp
} from 'lucide-react';

export default function App() {
  return (
    <div className="min-h-screen bg-[#121316] text-white font-sans flex flex-col overflow-hidden h-screen">
      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        <aside className="w-64 bg-[#18191d] flex flex-col justify-between z-20 shadow-xl">
          <div className="p-6">
            <div className="flex items-center gap-2 mb-10 text-[#ff7b00] font-bold text-xl tracking-wide">
              <div className="w-6 h-6 flex items-center justify-center">
                <svg viewBox="0 0 24 24" fill="currentColor" className="w-6 h-6">
                  <path d="M13 2L3 14H12L11 22L21 10H12L13 2Z" />
                </svg>
              </div>
              RhythmoTune
            </div>

            <nav className="space-y-1">
              <a href="#" className="flex items-center gap-4 px-4 py-3 bg-[#2a2b30] rounded-xl text-white font-medium">
                <Home className="w-5 h-5" />
                Home
              </a>
              <a href="#" className="flex items-center gap-4 px-4 py-3 text-gray-400 hover:text-white transition-colors font-medium">
                <LayoutGrid className="w-5 h-5" />
                Categories
              </a>
              <a href="#" className="flex items-center gap-4 px-4 py-3 text-gray-400 hover:text-white transition-colors font-medium">
                <User className="w-5 h-5" />
                Artists
              </a>
            </nav>

            <div className="mt-8">
              <div className="flex items-center justify-between px-4 py-2 text-gray-400 font-medium cursor-pointer hover:text-white transition-colors">
                <div className="flex items-center gap-4">
                  <ListMusic className="w-5 h-5" />
                  Playlists
                </div>
                <ChevronDown className="w-4 h-4" />
              </div>
              <div className="mt-2 space-y-3 pl-12">
                <a href="#" className="flex items-center gap-3 text-sm text-gray-400 hover:text-white transition-colors">
                  <img src="https://picsum.photos/seed/vibes/32/32" alt="Vibes" className="w-6 h-6 rounded-md object-cover" referrerPolicy="no-referrer" />
                  Vibes &amp; Chill
                </a>
                <a href="#" className="flex items-center gap-3 text-sm text-gray-400 hover:text-white transition-colors">
                  <img src="https://picsum.photos/seed/morning/32/32" alt="Morning" className="w-6 h-6 rounded-md object-cover" referrerPolicy="no-referrer" />
                  Morning Boost
                </a>
                <a href="#" className="flex items-center gap-3 text-sm text-gray-400 hover:text-white transition-colors">
                  <img src="https://picsum.photos/seed/rhythm/32/32" alt="Rhythm" className="w-6 h-6 rounded-md object-cover" referrerPolicy="no-referrer" />
                  Rhythm &amp; Energy
                </a>
              </div>
            </div>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto p-8 relative">
          {/* Top Bar */}
          <header className="flex items-center justify-between mb-10">
            <div className="relative w-[400px]">
              <Search className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Search for a song"
                className="w-full bg-[#1f2025] text-sm text-white rounded-full py-3 pl-12 pr-4 focus:outline-none focus:ring-1 focus:ring-gray-600 placeholder-gray-500"
              />
            </div>
            {/* User login, like, settings removed as requested */}
          </header>

          {/* Hero Carousel */}
          <div className="relative h-[340px] flex items-center justify-center mb-12 w-full max-w-5xl mx-auto">
            {/* Far Left */}
            <div className="absolute left-0 w-56 h-64 rounded-3xl overflow-hidden opacity-40 transform scale-90 z-10 transition-all duration-300">
              <img src="https://picsum.photos/seed/hero1/400/400" alt="Cover" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
            </div>
            {/* Mid Left */}
            <div className="absolute left-[15%] w-64 h-72 rounded-3xl overflow-hidden opacity-70 transform scale-95 z-20 shadow-2xl transition-all duration-300">
              <img src="https://picsum.photos/seed/hero2/400/400" alt="Cover" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
            </div>
            
            {/* Center Image */}
            <div className="relative z-30 w-80 h-80 rounded-3xl overflow-hidden shadow-2xl shadow-black/60 group cursor-pointer transition-all duration-300 hover:scale-105">
              <img src="https://picsum.photos/seed/hero3/600/600" alt="Echoes of Midnight" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#121316]/90 via-[#121316]/20 to-transparent flex flex-col justify-end p-6">
                <h2 className="text-2xl font-bold mb-1">Echoes of Midnight</h2>
                <p className="text-gray-300 text-sm">Jon Hickman</p>
              </div>
              <button className="absolute bottom-6 right-6 w-12 h-12 bg-white/10 backdrop-blur-md border border-white/20 rounded-full flex items-center justify-center hover:bg-white/20 transition-colors">
                <Play className="w-5 h-5 text-white fill-white ml-1" />
              </button>
            </div>

            {/* Mid Right */}
            <div className="absolute right-[15%] w-64 h-72 rounded-3xl overflow-hidden opacity-70 transform scale-95 z-20 shadow-2xl transition-all duration-300">
              <img src="https://picsum.photos/seed/hero4/400/400" alt="Cover" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
            </div>
            {/* Far Right */}
            <div className="absolute right-0 w-56 h-64 rounded-3xl overflow-hidden opacity-40 transform scale-90 z-10 transition-all duration-300">
              <img src="https://picsum.photos/seed/hero5/400/400" alt="Cover" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
            </div>
          </div>

          {/* Categories */}
          <section className="mb-10 max-w-5xl mx-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold">Select Categories</h3>
              <div className="flex gap-2">
                <button className="w-8 h-8 rounded-full bg-[#1f2025] flex items-center justify-center hover:bg-[#2a2b30] transition-colors">
                  <ChevronLeft className="w-5 h-5 text-gray-400" />
                </button>
                <button className="w-8 h-8 rounded-full bg-[#1f2025] flex items-center justify-center hover:bg-[#2a2b30] transition-colors">
                  <ChevronRight className="w-5 h-5 text-gray-400" />
                </button>
              </div>
            </div>
            <div className="flex gap-3 overflow-x-auto pb-2 scrollbar-hide">
              {['All', 'Relax', 'Sad', 'Party', 'Romance', 'Energetic', 'Relaxing', 'Jazz', 'Alternative'].map((cat, i) => (
                <button
                  key={cat}
                  className={`px-5 py-1.5 rounded-full whitespace-nowrap text-sm transition-colors ${
                    i === 0 ? 'bg-[#2b8a7b] text-white font-medium' : 'border border-gray-700 text-gray-300 hover:border-gray-500 hover:text-white'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </section>

          {/* Popular Songs */}
          <section className="max-w-5xl mx-auto pb-8">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold">Popular songs</h3>
              <div className="flex gap-2">
                <button className="w-8 h-8 rounded-full bg-[#1f2025] flex items-center justify-center hover:bg-[#2a2b30] transition-colors">
                  <ChevronLeft className="w-5 h-5 text-gray-400" />
                </button>
                <button className="w-8 h-8 rounded-full bg-[#1f2025] flex items-center justify-center hover:bg-[#2a2b30] transition-colors">
                  <ChevronRight className="w-5 h-5 text-gray-400" />
                </button>
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
              {[
                { title: 'Golden Days', artist: 'Felix Carter', seed: 'pop1', bg: 'bg-[#b34a24]' },
                { title: 'Fading Horizon', artist: 'Ella Hunt', seed: 'pop2', bg: 'bg-[#1b5e55]' },
                { title: 'Waves of Time', artist: 'Lana Rivers', seed: 'pop3', bg: 'bg-[#2a3b6e]' },
                { title: 'Electric Dreams', artist: 'Mia Lowell', seed: 'pop4', bg: 'bg-[#8c4b20]' },
                { title: 'Shadows & Light', artist: 'Ryan Miles', seed: 'pop5', bg: 'bg-[#3d6e68]' },
                { title: 'Echoes of Midnight', artist: 'Jon Hickman', seed: 'pop6', bg: 'bg-[#7a2020]' },
              ].map((song) => (
                <div key={song.title} className={`group cursor-pointer rounded-2xl overflow-hidden relative aspect-[4/5] ${song.bg}`}>
                  <img src={`https://picsum.photos/seed/${song.seed}/200/200`} alt={song.title} className="absolute inset-0 w-full h-full object-cover opacity-80 group-hover:scale-105 transition-transform duration-500" referrerPolicy="no-referrer" />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/20 to-transparent flex flex-col justify-end p-4">
                    <h4 className="font-semibold text-sm truncate text-white">{song.title}</h4>
                    <p className="text-xs text-gray-300 truncate">{song.artist}</p>
                  </div>
                  <div className="absolute inset-0 bg-black/20 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                    <div className="w-10 h-10 bg-white/20 backdrop-blur-md rounded-full flex items-center justify-center">
                      <Play className="w-4 h-4 text-white fill-white ml-0.5" />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </main>
      </div>

      {/* Mini Player */}
      <footer className="h-20 bg-[#1f2025] border-t border-gray-800 px-6 flex items-center justify-between z-30 relative">
        {/* Current Song */}
        <div className="flex items-center gap-4 w-1/4 min-w-[200px]">
          <div className="relative w-12 h-12 rounded-lg overflow-hidden flex-shrink-0">
            <img src="https://picsum.photos/seed/hero3/64/64" alt="Current" className="w-full h-full object-cover" referrerPolicy="no-referrer" />
          </div>
          <div className="truncate">
            <h4 className="font-semibold text-sm truncate text-white">Echoes of Midnight</h4>
            <p className="text-xs text-gray-400 truncate">Jon Hickman</p>
          </div>
        </div>

        {/* Controls */}
        <div className="flex flex-col items-center gap-1.5 w-2/4 max-w-xl">
          <div className="flex items-center gap-6">
            <button className="text-gray-400 hover:text-white transition-colors">
              <SkipBack className="w-4 h-4 fill-current" />
            </button>
            <button className="w-8 h-8 bg-gray-400/20 hover:bg-gray-400/30 text-white rounded-full flex items-center justify-center transition-colors">
              <Play className="w-4 h-4 fill-current ml-0.5" />
            </button>
            <button className="text-gray-400 hover:text-white transition-colors">
              <SkipForward className="w-4 h-4 fill-current" />
            </button>
          </div>
          <div className="flex items-center gap-3 w-full">
            <span className="text-[10px] text-gray-400 w-8 text-right">0:53</span>
            <div className="flex-1 h-1 bg-gray-700 rounded-full relative cursor-pointer group">
              <div className="absolute left-0 top-0 h-full bg-gray-300 rounded-full w-1/4"></div>
              <div className="absolute left-1/4 top-1/2 -translate-y-1/2 w-2.5 h-2.5 bg-white rounded-full opacity-0 group-hover:opacity-100 transition-opacity shadow-md"></div>
            </div>
            <span className="text-[10px] text-gray-400 w-8">3:58</span>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-4 w-1/4 min-w-[200px] text-gray-400">
          <button className="hover:text-white transition-colors">
            <Heart className="w-4 h-4" />
          </button>
          <button className="hover:text-white transition-colors">
            <Shuffle className="w-4 h-4" />
          </button>
          <button className="hover:text-white transition-colors">
            <Repeat className="w-4 h-4" />
          </button>
          <button className="hover:text-white transition-colors">
            <Volume2 className="w-4 h-4" />
          </button>
          {/* Added Up Arrow as requested */}
          <button className="hover:text-white transition-colors ml-2">
            <ChevronUp className="w-5 h-5" />
          </button>
        </div>
      </footer>
    </div>
  );
}
