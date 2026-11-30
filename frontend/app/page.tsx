import { FinalCta } from "@/components/landing/final-cta";
import { GuestMarquee } from "@/components/landing/guest-marquee";
import { Hero } from "@/components/landing/hero";
import { HowItWorks } from "@/components/landing/how-it-works";
import { MotionProvider } from "@/components/landing/motion-provider";
import { Safety } from "@/components/landing/safety";
import { SamplePlan } from "@/components/landing/sample-plan";
import { SiteFooter } from "@/components/landing/site-footer";
import { SiteNav } from "@/components/landing/site-nav";

// Landing page. Sections are added in design order: nav, hero, marquee, how it works,
// sample plan, safety, final CTA, footer (see design/DESIGN_HANDOFF.md).
export default function Home() {
  return (
    <MotionProvider>
      {/* overflow-x-clip, not overflow-hidden: "hidden" would break the sticky pin in
          How it works. */}
      <div className="min-h-screen overflow-x-clip bg-ink text-paper">
        <main>
          {/* First screen: nav + hero fill exactly one viewport on desktop, so no scrolling. */}
          <div className="flex flex-col lg:h-svh">
            <SiteNav />
            <Hero />
          </div>
          {/* Below the fold: visible once the visitor starts scrolling. */}
          <GuestMarquee />
          <HowItWorks />
          <SamplePlan />
          <Safety />
          <FinalCta />
        </main>
        <SiteFooter />
      </div>
    </MotionProvider>
  );
}
