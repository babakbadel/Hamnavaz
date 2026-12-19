"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { filters } from "../lib/levels";
import { getInstruments, searchMusicians, type Musician } from "../lib/api";

const instruments = ["گیتار", "پیانو", "ویولن", "دف", "تار", "سه‌تار"];
const cities = ["تهران", "اصفهان", "شیراز", "مشهد", "تبریز"];
const styles = ["پاپ", "سنتی", "راک", "کلاسیک", "جاز"];

export default function HomePage() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [q, setQ] = useState("");
  const [city, setCity] = useState("");
  const [catalog, setCatalog] = useState(instruments);
  const [instrument, setInstrument] = useState("");
  const [skill, setSkill] = useState("");
  const [style, setStyle] = useState("");
  const [onlineMusicians, setOnlineMusicians] = useState<Musician[]>([]);
  const [onlineLoading, setOnlineLoading] = useState(true);
  const [onlineError, setOnlineError] = useState(false);

  useEffect(() => setLoggedIn(Boolean(localStorage.getItem("hamnavaz_token"))), []);

  useEffect(() => {
    let active = true;
    getInstruments().then(rows => {
      if (active && rows.length) setCatalog(rows.map(x=>x.name).sort((a,b)=>a.localeCompare(b,"fa")));
    }).catch(() => { /* Keep the starter list if the catalog is unavailable. */ });
    searchMusicians({ online: true, limit: 4 })
      .then((data) => {
        if (!active) return;
        setOnlineMusicians(data.results.slice(0, 4));
        setOnlineError(false);
      })
      .catch(() => {
        if (!active) return;
        setOnlineMusicians([]);
        setOnlineError(true);
      })
      .finally(() => {
        if (active) setOnlineLoading(false);
      });
    return () => { active = false; };
  }, []);

  function discover(e: FormEvent) {
    e.preventDefault();
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (city) params.set("city", city);
    if (instrument) params.set("instrument", instrument);
    if (skill) params.set("skill", skill);
    if (style) params.set("style", style);
    window.location.href = `/musicians?${params.toString()}`;
  }

  return <main className="hz-home">
    <style>{`
      .online-grid { display:grid !important; grid-template-columns:repeat(4,minmax(0,1fr)) !important; grid-auto-flow:row !important; grid-auto-columns:unset !important; overflow:visible !important; }
      .online-grid > * { min-width:0 !important; }
      .person-card,.teacher-card,.music-card,.concert-card,.ticket-card,.instrument-grid a { position:relative; border:1px solid rgba(215,181,106,.48) !important; box-shadow:0 0 0 1px rgba(215,181,106,.10),0 0 14px rgba(215,181,106,.16),0 10px 28px rgba(0,0,0,.28) !important; }
      .person-card:before,.teacher-card:before,.music-card:before,.concert-card:before,.ticket-card:before,.instrument-grid a:before { content:"";position:absolute;inset:-1px;border-radius:inherit;pointer-events:none;box-shadow:inset 0 0 12px rgba(215,181,106,.08),0 0 8px rgba(215,181,106,.12); }
      .person-card:hover,.teacher-card:hover,.music-card:hover,.concert-card:hover,.ticket-card:hover,.instrument-grid a:hover { border-color:#e7c978 !important; box-shadow:0 0 0 1px rgba(231,201,120,.30),0 0 22px rgba(215,181,106,.34),0 16px 42px rgba(0,0,0,.34) !important; transform:translateY(-3px); }
      .online-grid .person-card { box-shadow:0 0 0 1px rgba(215,181,106,.12),0 0 18px rgba(215,181,106,.22),0 10px 30px rgba(0,0,0,.3) !important; }
      .online-grid .online-dot { text-shadow:0 0 8px rgba(143,208,159,.65); }
      @media (max-width:900px) { .online-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; } }
      @media (max-width:600px) { .online-grid { gap:10px !important; } .online-grid .person-card { padding:12px; gap:8px; min-height:86px; } .online-grid .person-card h3 { font-size:14px; } .online-grid .person-card p { font-size:10px; } .online-grid .person-card small { font-size:9px; } .online-grid .online-dot { font-size:8px; } .online-grid .avatar { width:46px; height:46px; font-size:22px; } .person-card,.teacher-card,.music-card,.concert-card,.ticket-card,.instrument-grid a { box-shadow:0 0 0 1px rgba(215,181,106,.10),0 0 12px rgba(215,181,106,.14),0 8px 22px rgba(0,0,0,.25) !important; } }
    `}</style>
    <section className="home-hero container">
      <div className="hero-copy">
        <p className="eyebrow">جامعه‌ای برای آدم‌های موسیقی</p>
        <h1>هم‌نوازت را پیدا کن،<br/><span>گروهت را بساز.</span></h1>
        <p className="lead">ساز و شهرت را انتخاب کن. برای تمرین، ضبط یا اجرا با نوازنده‌های دیگر آشنا شو.</p>
        <form className="discover-panel" onSubmit={discover}>
          <div className="discover-title"><span>🔎</span><div><strong>هم‌نوازت را پیدا کن</strong><small>بر اساس شهر، ساز، مهارت و سبک</small></div></div>
          <input value={q} onChange={e => setQ(e.target.value)} placeholder="نام نوازنده، ساز یا سبک..." aria-label="جستجو" />
          <div className="filter-grid">
            <select aria-label="انتخاب شهر" value={city} onChange={e => setCity(e.target.value)}><option value="">📍 همه شهرها</option>{cities.map(x => <option key={x}>{x}</option>)}</select>
            <select aria-label="انتخاب ساز" value={instrument} onChange={e => setInstrument(e.target.value)}><option value="">🎸 همه سازها</option>{catalog.map(x => <option key={x}>{x}</option>)}</select>
            <select aria-label="انتخاب مهارت" value={skill} onChange={e => setSkill(e.target.value)}><option value="">⭐ همه مهارت‌ها</option>{filters.map(([id,label]) => <option key={id} value={id}>{label}</option>)}</select>
            <select aria-label="انتخاب سبک" value={style} onChange={e => setStyle(e.target.value)}><option value="">🎵 همه سبک‌ها</option>{styles.map(x => <option key={x}>{x}</option>)}</select>
          </div>
          <div className="hn-home-actions">
            <button type="submit">پیدا کردن هم‌نواز</button>
            <Link href="/bands?new=1">＋ تشکیل بند</Link>
          </div>
        </form>
      </div>
      <Link className="hn-record" href="/bands"><div aria-hidden="true" className="hn-vinyl" />
        <div><small>عضویت در گروه</small><strong>کدام گروه به ساز تو نیاز دارد؟</strong><span>دیدن گروه‌ها ←</span></div>
      </Link>
    </section>

    <section className="section container"><SectionHead title="همین حالا آنلاین‌اند" text="اگر می‌خواهی همین امروز شروع کنی، از نوازنده‌هایی که آنلاین هستند پیدا کن." action="مشاهده همه" href="/musicians?online=true"/><div className="people-grid online-grid">
      {onlineLoading && <div className="person-card"><div><h3>در حال دریافت نوازنده‌ها…</h3><p>اتصال به همنواز</p></div></div>}
      {!onlineLoading && onlineMusicians.map((p) => <Link href={`/musicians/${encodeURIComponent(p.user_id)}`} className="person-card" key={p.id}>
        <div className="avatar">{p.avatar_url ? <img src={p.avatar_url} alt="" width={52} height={52} /> : "🎵"}</div>
        <div><h3>{p.display_name}</h3><p>نوازنده همنواز</p><small>📍 {p.city_name || p.city || "شهر ثبت نشده"}</small></div>
        <b className="online-dot">● آنلاین</b>
      </Link>)}
      {!onlineLoading && onlineMusicians.length === 0 && <div className="person-card"><div><h3>{onlineError ? "اتصال به سرویس همنواز برقرار نشد" : "نوازنده‌ای آنلاین نیست"}</h3><p>{onlineError ? "لطفاً چند لحظه بعد دوباره تلاش کن." : "وقتی نوازنده‌ها آنلاین شوند اینجا نمایش داده می‌شوند."}</p></div></div>}
    </div></section>

    <section className="section container"><SectionHead title="سازت را انتخاب کن" text="نوازنده‌ها و مدرس‌های ساز موردعلاقه‌ات را سریع‌تر پیدا کن."/><div className="instrument-grid" style={{gridAutoFlow: "row", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gridAutoColumns: "unset", overflowX: "visible"}}>{instruments.map(x => <Link href={`/musicians?instrument=${encodeURIComponent(x)}`} key={x}><span>{instrumentIcon(x)}</span><b>{x}</b><small>پیدا کردن نوازنده</small></Link>)}<Link className="instrument-more" href="/instruments"><span>＋</span><b>همه سازها</b><small>مشاهده سازهای بیشتر</small></Link></div></section>

    <section className="final-cta container"><div><p className="eyebrow">شروع همنوازی</p><h2>{loggedIn ? "آماده‌ای همکاری بعدی‌ات را شروع کنی؟" : "موسیقی منتظر همنواز توست."}</h2></div><Link href={loggedIn ? "/musicians" : "/auth/register"} className="primary-btn">{loggedIn ? "پیدا کردن همنواز" : "ساخت پروفایل موسیقی"}</Link></section>
  </main>;
}

function SectionHead({ title, text, action, href }: { title: string; text: string; action?: string; href?: string }) {
  return <div className="section-head"><div><h2>{title}</h2><p>{text}</p></div>{action && href && <Link href={href}>{action} ←</Link>}</div>;
}

function instrumentIcon(name: string) { return ({"گیتار":"🎸","پیانو":"🎹","ویولن":"🎻","دف":"🥁","تار":"🪕","سه‌تار":"🎵"} as Record<string,string>)[name] || "🎵"; }
