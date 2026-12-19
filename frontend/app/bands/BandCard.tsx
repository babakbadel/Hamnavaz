"use client";
import { skillLabel } from "../../lib/levels";
import Link from "next/link";
import { useState } from "react";
import {
  closeBand,
  findPlayers,
  invitePlayer,
  joinBand,
  respond,
  type Band,
  type BandSeat,
  type Candidate,
  type Playing,
  type Player,
  type SeatReply,
} from "../../lib/api";
import type { Run } from "./BandRoom";

type Props = { band: Band; current: number; playing: Playing[]; run: Run; busy: boolean; play: () => void };
const statuses = {
  accepted: "عضو گروه",
  invited: "دعوت‌نامه",
  applied: "درخواست عضویت",
  declined: "رد شد",
  filled: "جایگاه پر شد",
  cancelled: "لغو شد",
};

function Name({ person }: { person: Player }) {
  return (
    <Link className="br-name" href={`/musicians/${person.user_id}`}>
      {person.display_name}
    </Link>
  );
}

export default function BandCard(props: Props) {
  const { band, current, busy, run } = props;
  const owner = current === band.owner.user_id;
  const empty = band.seats.filter((s) => !s.member).length;
  return (
    <article className="br-box">
      <div className="br-between">
        <small className="br-purpose">
          {band.city}　 /　 {band.purpose}
        </small>
        <span className="br-dot">
          {band.closed ? "جذب بسته" : empty ? `${empty.toLocaleString("fa")} جای خالی` : "تکمیل شد"}
        </span>
      </div>
      <h2>{band.name}</h2>
      <p>
        سرپرست گروه　
        <Name person={band.owner} /> {owner && " (تو)"}
      </p>
      <div className="br-meta">
        <span>{band.practice}</span>
        <span>{band.venue}</span>
        <span>{band.payment}</span>
      </div>
      {band.seats.map((seat) => (
        <Position key={seat.id} seat={seat} {...props} />
      ))}
      {owner && !band.closed && (
        <button
          className="br-subtle"
          disabled={busy}
          onClick={() => {
            if (confirm("جذب عضو بسته و درخواست‌های باز لغو شوند؟ این اقدام برگشت‌پذیر نیست."))
              void run(() => closeBand(band.id), "جذب عضو بسته شد.", "mine");
          }}
        >
          بستن جذب عضو
        </button>
      )}
    </article>
  );
}

function Position({ seat, band, current, playing, run, busy, play }: Props & { seat: BandSeat }) {
  const owner = current === band.owner.user_id;
  const involved = band.seats.some((s) => s.replies.some((r) => r.person.user_id === current));
  const plays = playing.some((item) => item.instrument_id === seat.instrument_id);
  const [picks, setPicks] = useState<Candidate[]>();
  const [searching, setSearching] = useState(false);
  const [failed, setFailed] = useState(false);
  async function search() {
    if (picks) {
      setPicks(undefined);
      return;
    }
    setSearching(true);
    setFailed(false);
    try {
      setPicks(await findPlayers(band.id, seat.id));
    } catch {
      setFailed(true);
    } finally {
      setSearching(false);
    }
  }
  function decision(r: SeatReply) {
    const recipient = (owner && r.status === "applied") || (!owner && r.status === "invited");
    const pending = r.status === "invited" || r.status === "applied";
    const act = (a: "accept" | "decline" | "cancel" | "leave", message: string) =>
      void run(() => respond(band.id, r.id, a), message, "mine");
    if (r.status === "accepted" && owner) return null;
    return (
      <div key={r.id} className="br-reply">
        <div>
          {owner && <Name person={r.person} />} {statuses[r.status]}
        </div>
        {pending && recipient && (
          <div className="br-line">
            <button className="br-gold" disabled={busy} onClick={() => act("accept", "عضویت تأیید شد.")}>
              پذیرش
            </button>
            <button disabled={busy} onClick={() => act("decline", "پیشنهاد رد شد.")}>
              رد کردن
            </button>
          </div>
        )}
        {pending && !recipient && (
          <button disabled={busy} onClick={() => act("cancel", "لغو شد.")}>
            لغو
          </button>
        )}
        {r.status === "accepted" && !owner && (
          <button
            disabled={busy}
            onClick={() => {
              if (confirm("از گروه خارج شوی؟")) act("leave", "از گروه خارج شدی.");
            }}
          >
            خروج از گروه
          </button>
        )}
      </div>
    );
  }
  return (
    <section className="br-seat">
      <div className="br-between">
        <strong>{seat.instrument}</strong>
        {seat.member ? (
          <Name person={seat.member} />
        ) : (
          !band.closed &&
          (owner ? (
            <button disabled={busy || searching} onClick={search}>
              {picks ? "بستن فهرست" : searching ? "در حال جستجو…" : "پیشنهاد نوازنده"}
            </button>
          ) : (
            !involved &&
            (plays ? (
              <button
                className="br-gold"
                disabled={busy}
                onClick={() =>
                  void run(() => joinBand(band.id, seat.id), "درخواست برای سرپرست گروه ثبت شد.", "mine")
                }
              >
                درخواست عضویت
              </button>
            ) : (
              <button disabled={busy} onClick={play}>
                ثبت ساز در پروفایل
              </button>
            ))
          ))
        )}
      </div>
      {failed && <p role="alert">فهرست دریافت نشد. دوباره تلاش کن.</p>}
      {picks && !picks.length && <p>فعلاً نوازنده دیگری برای این ساز ثبت نشده است.</p>}
      {picks?.map((p) => (
        <div key={p.user_id} className="br-reply">
          <div>
            <Name person={p} />
            <small>
              {[p.same_city ? "هم‌شهر" : p.city, skillLabel(p.level), p.primary ? "ساز اصلی" : ""]
                .filter(Boolean)
                .join(" · ")}
            </small>
          </div>
          <button
            className="br-gold"
            disabled={busy}
            onClick={() =>
              void run(() => invitePlayer(band.id, seat.id, p.user_id), "دعوت‌نامه فرستاده شد.", "mine")
            }
          >
            دعوت
          </button>
        </div>
      ))}
      {seat.replies.map(decision)}
    </section>
  );
}
