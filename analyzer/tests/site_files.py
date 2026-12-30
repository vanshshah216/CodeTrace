"""A small website: pages that read a hosted database directly, one request of its own, and ready-made parts."""

SITE = {
    "app/layout.tsx": """import type { Metadata } from 'next'
export const metadata: Metadata = {
  title: 'City Library',
  description: 'Books for everyone in the city. Ask us at library@example.org',
}
export default function RootLayout({ children }) { return <html><body>{children}</body></html> }
""",
    "app/page.tsx": """import { Menu } from '@/components/menu'
import { Welcome } from '@/components/welcome'
export default function HomePage() { return <main><Menu /><Welcome /></main> }
""",
    "app/books/page.tsx": """'use client'
import { useEffect, useMemo, useState } from 'react'
import { Menu } from '@/components/menu'
import { Button } from '@/components/ui/button'
import { store } from '@/lib/store'
export default function BooksPage() {
  const [books, setBooks] = useState([])
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  const long = useMemo(() => search.length > 3, [search])
  useEffect(() => {
    store.getBooks(page, search).then(setBooks)
  }, [page, search])
  useEffect(() => {
    setPage(1)
  }, [long])
  useEffect(() => {
    document.title = 'Books'
  }, [])
  return <div><Menu /><Button onClick={() => setOpen(true)} />{books.length}</div>
}
""",
    "app/books/[id]/page.tsx": """'use client'
import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import { supabase } from '@/lib/client'
export default function BookPage() {
  const params = useParams()
  const [book, setBook] = useState(null)
  const [reviews, setReviews] = useState([])
  async function load(id) {
    setBook(await supabase.from('books').select('*').eq('id', id).single())
    setReviews(await supabase.from('reviews').select('*').eq('book_id', id))
  }
  useEffect(() => {
    load(params.id)
  }, [params])
  return <p>{book?.title}</p>
}
""",
    "app/people/page.tsx": """import { store } from '@/lib/store'
export default async function PeoplePage() {
  const people = await store.getStaff()
  return <ul>{people.length}</ul>
}
""",
    "app/contact/page.tsx": """'use client'
import { useState } from 'react'
export default function ContactPage() {
  const [text, setText] = useState('')
  const send = async (event) => {
    event.preventDefault()
    await fetch('/api/contact', { method: 'POST', body: JSON.stringify({ text }) })
  }
  return <form onSubmit={send}><input onChange={(e) => setText(e.target.value)} /></form>
}
""",
    "app/api/contact/route.ts": """import nodemailer from 'nodemailer'
import { NextResponse } from 'next/server'
const lastByAddress = new Map<string, number>()
function tooFast(address: string) {
  const last = lastByAddress.get(address) ?? 0
  lastByAddress.set(address, Date.now())
  return Date.now() - last < 1000
}
export async function POST(request: Request) {
  const { text } = await request.json()
  if (tooFast(request.headers.get('x-real-ip') ?? '')) {
    return NextResponse.json({ error: 'Slow down' }, { status: 429 })
  }
  if (!text) {
    return NextResponse.json({ error: 'Empty' }, { status: 400 })
  }
  const mail = nodemailer.createTransport({ auth: { user: process.env.MAIL_USER, pass: process.env.MAIL_PASSWORD } })
  await mail.sendMail({ to: process.env.MAIL_USER, text })
  return NextResponse.json({ ok: true })
}
""",
    "lib/client.ts": """import { createClient } from '@supabase/supabase-js'
export const supabase = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_KEY!)
""",
    "lib/store.ts": """import { supabase } from './client'
export const store = {
  getBooks: async (page, search) => {
    const { data } = await supabase.from('books').select('*').ilike('title', search).range(page * 10, page * 10 + 9)
    return data
  },
  getStaff: async () => {
    const { data } = await supabase.from('staff').select('*').order('name')
    return data
  },
  getEvents: async () => {
    const { data } = await supabase.from('events').select('*').limit(5)
    return data
  },
}
""",
    "lib/forgotten.ts": "export function addUp(a: number, b: number) { return a + b }\n",
    "components/menu.tsx": "export function Menu() { return <nav>Menu</nav> }\n",
    "components/welcome.tsx": """import { Opening } from './opening'
import { store } from '@/lib/store'
export async function Welcome() { const events = await store.getEvents(); return <section><Opening />{events.length}</section> }
""",
    "components/opening.tsx": "export function Opening() { return <p>Open today</p> }\n",
    **{f"components/ui/{name}.tsx": f"export function {name.title()}(props) {{ return <div {{...props}} /> }}\n" for name in ("button", "card", "badge", "input")},
    "components/ui/chart.tsx": "function useChart() { return 1 }\nexport function Chart() { return useChart() }\nexport function Bars() { return useChart() }\n",
}
CONFIGS = {
    "package.json": """{"name": "library", "scripts": {"build": "next build", "dev": "next dev"},
        "dependencies": {"next": "15", "react": "19", "nodemailer": "7", "@supabase/supabase-js": "2"}}""",
    "tsconfig.json": '{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["./*"]}}}',
}

ROUTER = {
    "src/App.jsx": """import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Home from './pages/Home'
import Shop from './pages/Shop'
import { Account } from './pages/Account'
export default function App() {
  return <BrowserRouter><Routes>
    <Route path="/" element={<Home />} />
    <Route path="/shop" element={<Shop />} />
    <Route path="/shop/:category" element={<Shop />} />
    <Route path="/account"><Route path="orders" element={<Account />} /></Route>
  </Routes></BrowserRouter>
}
""",
    "src/pages/Home.jsx": "export default function Home() { return <h1>Hi</h1> }\n",
    "src/pages/Shop.jsx": "export default function Shop() { const load = () => fetch('/api/items'); load(); return <h1>Shop</h1> }\n",
    "src/pages/Account.jsx": "export function Account() { return <h1>You</h1> }\n",
    "server.js": "const express = require('express');\nconst app = express();\napp.get('/api/items', (req, res) => res.json([]));\n",
}
