import { Suspense } from "react";
import type { Metadata } from "next";
import BandRoom from "./BandRoom";
import "./bands.css";

export const metadata: Metadata = { title: "تشکیل بند و عضویت در گروه | همنواز" };

export default function BandsPage() {
  return (
    <Suspense fallback={<p role="status">در حال آماده‌سازی…</p>}>
      <BandRoom />
    </Suspense>
  );
}
