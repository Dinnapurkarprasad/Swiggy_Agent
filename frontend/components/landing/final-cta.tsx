import { ArrowRight } from "lucide-react";
import * as motion from "motion/react-client";
import Link from "next/link";

export function FinalCta() {
  return (
    <section id="start" className="mx-auto max-w-[1240px] px-5 pb-20 pt-24 text-center sm:px-8 lg:pt-32">
      <motion.h2
        initial={{ opacity: 0, y: 16 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.6 }}
        transition={{ duration: 0.6, ease: [0.2, 0.7, 0.2, 1] }}
        className="text-[38px] leading-[1.04] tracking-[-0.035em] sm:text-[56px]"
      >
        Your next party, <span className="text-brand">already planned.</span>
      </motion.h2>
      <div className="mt-8 flex justify-center">
        <Link
          href="/host"
          className="inline-flex min-h-[52px] items-center gap-2.5 rounded-xl bg-brand px-[26px] py-4 text-[17px] font-semibold text-ink transition-colors hover:bg-brand/90"
        >
          Create a party, free
          <ArrowRight className="size-[18px]" aria-hidden />
        </Link>
      </div>
    </section>
  );
}
