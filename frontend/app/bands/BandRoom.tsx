"use client";

import { skillLabel, levels } from "../../lib/levels";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import {
  ApiError,
  addPlaying,
  getBands,
  getInstruments,
  getMyProfile,
  getPlaying,
  newBand,
  removePlaying,
  type Band,
  type BandScope,
  type Instrument,
  type Musician,
  type Playing,
} from "../../lib/api";
import BandCard from "./BandCard";

const tabs = [
  ["open", "در حال جذب"],
  ["fit", "برای ساز من"],
  ["mine", "گروه‌ها و دعوت‌ها"],
] as const;

type Panel = "list" | "new" | "play";
type Gate = "loading" | "login" | "profile" | "offline" | "ready";
type Account = { profile: Musician; catalog: Instrument[]; playing: Playing[] };
export type Run = (work: () => Promise<unknown>, message: string, target?: BandScope) => Promise<void>;

function feedback(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 401) return "دوباره وارد حساب شو.";
    if (error.status === 403) return "فقط طرف مقابل می‌تواند پاسخ بدهد.";
    if (error.status === 409) return "وضعیت این جایگاه تغییر کرده یا قبلاً درخواست داده‌ای. فهرست را تازه کن.";
    if (error.status === 422) return "مشخصات گروه و ساز ثبت‌شده در پروفایل را بررسی کن.";
    if (error.status === 429) return "سقف گروه‌های باز یا درخواست‌های این جایگاه پر شده است.";
    if (error.status === 400) return "این ساز قبلاً ثبت شده است.";
  }
  return "ارتباط با همنواز برقرار نشد. دوباره تلاش کن.";
}

export default function BandRoom() {
  const [gate, setGate] = useState<Gate>("loading");
  const [account, setAccount] = useState<Account>();
  const [bands, setBands] = useState<Band[]>([]);
  const [scope, setScope] = useState<BandScope>("open");
  const [panel, setPanel] = useState<Panel>("list");
  const [page, setPage] = useState(1);
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const query = useSearchParams();
  useEffect(() => {
    setPanel(query.has("new") ? "new" : query.has("play") ? "play" : "list");
  }, [query]);

  useEffect(() => {
    if (!localStorage.getItem("hamnavaz_token")) {
      setGate("login");
      return;
    }
    let ignore = false;
    setLoading(true);
    Promise.all([getMyProfile(), getInstruments(), getPlaying(), getBands(scope, page)])
      .then(([profile, catalog, playing, list]) => {
        if (ignore) return;
        setAccount({ profile, catalog: catalog.sort((a, b) => a.name.localeCompare(b.name, "fa")), playing });
        setBands(list);
        setGate("ready");
      })
      .catch((e) => {
        if (ignore) return;
        if (e instanceof ApiError && e.status === 401) setGate("login");
        else if (e instanceof ApiError && e.status === 404 && /profile/i.test(e.message)) setGate("profile");
        else setGate("offline");
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, [scope, page, refresh]);

  function view(next: Panel, nextScope = scope) {
    setError("");
    setMessage("");
    setPanel(next);
    setScope(nextScope);
    setPage(1);
    window.scrollTo(0, 0);
    window.history.replaceState(null, "", "/bands/" + (next === "list" ? "" : "?" + next + "=1"));
  }

  const run: Run = async (work, success, target) => {
    if (busy) return;
    setBusy(true);
    setMessage("");
    setError("");
    try {
      await work();
      if (target) view("list", target);
      setMessage(success);
      setRefresh((r) => r + 1);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) setGate("login");
      setError(feedback(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="br" dir="rtl">
      <header className="br-head">
        <div className="hn-vinyl" aria-hidden="true" />
        <div className="br-copy">
          <small>همنواز　 /　 گروه‌های موسیقی</small>
          <h1>{panel === "new" ? "گروهت را بساز" : panel === "play" ? "سازهای من" : "جای تو در گروه"}</h1>
          <p>
            {panel === "new"
              ? "برای هر نوازنده‌ای که نیاز داری یک جایگاه اضافه کن."
              : "سازت را ثبت کن تا گروه‌هایی را که به تو نیاز دارند ببینی."}
          </p>
        </div>
      </header>
      {gate === "loading" && <p role="status">در حال دریافت گروه‌ها…</p>}
      {gate === "login" && (
        <section className="br-box">
          <h2>برای دیدن گروه‌ها وارد شو</h2>
          <p>بعد از ورود، نام نمایشی و شهر خودت را در پروفایل ثبت کن.</p>
          <div className="br-line">
            <Link className="br-gold" href="/auth/login">
              ورود
            </Link>
            <Link href="/auth/register">ساخت حساب</Link>
          </div>
        </section>
      )}
      {gate === "profile" && (
        <section className="br-box">
          <h2>اول پروفایل موسیقی‌ات را بساز</h2>
          <Link className="br-gold" href="/profile/edit">
            تکمیل پروفایل
          </Link>
        </section>
      )}
      {gate === "offline" && (
        <section className="br-box" role="alert">
          فهرست گروه‌ها در دسترس نیست. <button onClick={() => setRefresh((r) => r + 1)}>تلاش دوباره</button>
        </section>
      )}
      {gate === "ready" && account && (
        <>
          <div className="br-tools">
            {panel === "list" ? (
              <>
                <button className="br-gold" onClick={() => view("new")}>
                  ＋ تشکیل بند
                </button>
                <button onClick={() => view("play")}>
                  سازهای من ({account.playing.length.toLocaleString("fa")})
                </button>
                <button
                  className="br-refresh"
                  aria-label="تازه‌سازی"
                  title="تازه‌سازی"
                  disabled={busy || loading}
                  onClick={() => {
                    setError("");
                    setMessage("");
                    setRefresh((r) => r + 1);
                  }}
                >
                  ↻
                </button>
              </>
            ) : (
              <button disabled={busy} onClick={() => view("list")}>
                → بازگشت به گروه‌ها
              </button>
            )}
          </div>
          {(message || error) && (
            <div className={error ? "br-error" : "br-ok"} role={error ? "alert" : "status"}>
              {error || message}
            </div>
          )}
          {panel === "new" && <CreateForm account={account} run={run} busy={busy || loading} />}
          {panel === "play" && (
            <PlayingForm
              account={account}
              run={run}
              busy={busy || loading}
              done={() => view("list", "fit")}
            />
          )}
          {panel === "list" && (
            <>
              <nav className="br-tabs" aria-label="فیلتر گروه‌ها">
                {tabs.map(([value, name]) => (
                  <button
                    key={value}
                    aria-pressed={scope === value}
                    disabled={busy}
                    onClick={() => view("list", value)}
                  >
                    {name}
                  </button>
                ))}
              </nav>
              {loading ? (
                <p role="status">در حال دریافت گروه‌ها…</p>
              ) : (
                <section aria-label="گروه‌ها" className="br-grid">
                  {bands.map((band) => (
                    <BandCard
                      key={band.id}
                      band={band}
                      current={account.profile.user_id}
                      playing={account.playing}
                      run={run}
                      busy={busy}
                      play={() => view("play")}
                    />
                  ))}
                  {!bands.length && (
                    <div className="br-box br-empty">
                      <h2>
                        {page > 1
                          ? "به پایان فهرست رسیدی."
                          : scope === "mine"
                            ? "هنوز گروه یا دعوتی نداری."
                            : scope === "fit" && !account.playing.length
                              ? "کدام ساز را می‌نوازی؟"
                              : "فعلاً گروهی با این شرایط عضو نمی‌گیرد."}
                      </h2>
                      {page === 1 &&
                        (scope === "fit" && !account.playing.length ? (
                          <button onClick={() => view("play")}>ثبت ساز</button>
                        ) : (
                          <button onClick={() => view("new")}>ساخت گروه جدید</button>
                        ))}
                    </div>
                  )}
                </section>
              )}
              <div className="br-line">
                {page > 1 && (
                  <button disabled={busy || loading} onClick={() => setPage(page - 1)}>
                    صفحه قبل
                  </button>
                )}
                {bands.length === 20 && (
                  <button disabled={busy || loading} onClick={() => setPage(page + 1)}>
                    صفحه بعد
                  </button>
                )}
              </div>
            </>
          )}
        </>
      )}
    </main>
  );
}

type FormProps = { account: Account; busy: boolean; run: Run };
function CreateForm({ account, busy, run }: FormProps) {
  const [seats, setSeats] = useState([""]);
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const field = (name: string) => String(data.get(name) || "").trim();
    void run(
      () =>
        newBand({
          name: field("name"),
          city: field("city"),
          practice: field("practice"),
          purpose: field("purpose"),
          venue: field("venue"),
          payment: field("payment"),
          instruments: seats,
        }),
      "گروه ساخته شد. برای هر جایگاه می‌توانی نوازنده دعوت کنی.",
      "mine",
    );
  }
  return (
    <form className="br-box" onSubmit={submit}>
      <div className="br-fields">
        <label>
          نام گروه
          <input required minLength={2} maxLength={80} name="name" placeholder="مثلاً صدای زاینده‌رود" />
        </label>
        <label>
          شهر
          <input
            name="city"
            required
            minLength={2}
            maxLength={80}
            defaultValue={account.profile.city || ""}
          />
        </label>
        <label>
          هدف گروه
          <select name="purpose">
            <option>تمرین</option>
            <option>اجرای زنده</option>
            <option>ضبط</option>
            <option>اجرای خیریه</option>
          </select>
        </label>
        <label>
          روز و ساعت تمرین
          <input
            required
            minLength={2}
            maxLength={100}
            name="practice"
            placeholder="مثلاً پنجشنبه‌ها ساعت ۱۸"
          />
        </label>
        <label>
          مکان تمرین
          <select name="venue">
            <option>مکان داریم</option>
            <option>نیاز به مکان</option>
            <option>آنلاین</option>
          </select>
        </label>
        <label>
          نوع همکاری
          <select name="payment">
            <option>توافقی</option>
            <option>رایگان</option>
            <option>با دستمزد</option>
          </select>
        </label>
      </div>
      <h2>نوازندگان مورد نیاز</h2>
      {seats.map((id, i) => (
        <div className="br-line" key={i}>
          <select
            aria-label={`ساز جایگاه ${i + 1}`}
            required
            value={id}
            onChange={(e) => setSeats(seats.map((v, j) => (j === i ? e.target.value : v)))}
          >
            <option value="">انتخاب ساز</option>
            {account.catalog.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
          {seats.length > 1 && (
            <button type="button" onClick={() => setSeats(seats.filter((_, j) => i !== j))}>
              حذف
            </button>
          )}
        </div>
      ))}
      {seats.length < 8 && (
        <button type="button" onClick={() => setSeats([...seats, ""])}>
          ＋ جایگاه دیگر
        </button>
      )}
      <p>اطلاعات گروه را اعضای همنواز می‌بینند. شماره تماس و آدرس دقیق ننویس.</p>
      <button className="br-gold" type="submit" disabled={busy}>
        ساخت گروه و جذب عضو
      </button>
    </form>
  );
}

function PlayingForm({ account, busy, run, done }: FormProps & { done: () => void }) {
  const available = account.catalog.filter(
    (x) => !account.playing.some((item) => item.instrument_id === x.id),
  );
  return (
    <section className="br-box">
      {account.playing.map((i) => {
        const name = account.catalog.find((x) => x.id === i.instrument_id)?.name;
        return (
          <div key={i.instrument_id} className="br-between">
            <strong>
              {name} · {skillLabel(i.level)} {i.is_primary && "· ساز اصلی"}
            </strong>
            <button
              disabled={busy}
              onClick={() => {
                if (confirm("این ساز از پروفایل حذف شود؟"))
                  void run(() => removePlaying(i.instrument_id), "ساز حذف شد.");
              }}
            >
              حذف
            </button>
          </div>
        );
      })}
      {available.length > 0 && (
        <form
          key={account.playing.length}
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            void run(
              () => addPlaying(String(f.get("instrument")), String(f.get("level")), f.has("primary")),
              "ساز در پروفایلت ذخیره شد.",
            );
          }}
        >
          <div className="br-fields">
            <label>
              ساز من
              <select aria-label="ساز من" name="instrument" required>
                <option value="">انتخاب ساز</option>
                {available.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              مهارت من
              <select name="level">
                {levels.map(([value, label], i) => (
                  <option key={value} value={value}>
                    {label} · {"★".repeat(i + 1)}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label className="br-check">
            <input type="checkbox" name="primary" defaultChecked={!account.playing.length} />
            ساز اصلی من است
          </label>
          <button className="br-gold" disabled={busy}>
            ثبت ساز
          </button>
        </form>
      )}
      <p>هر ساز را جدا ثبت کن. سطح مهارت را خودت تعیین می‌کنی.</p>
      <button onClick={done} disabled={busy}>
        دیدن گروه‌های مناسب من ←
      </button>
    </section>
  );
}
