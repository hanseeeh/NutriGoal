import Logo from "@/components/ui/Logo";

const TEPI = "px-[2.5%]";

export default function Footer() {
  return (
    <footer className="relative overflow-hidden border-t border-neutral-200 bg-white
                       text-black">
      <div className={`${TEPI} flex flex-col items-center gap-4 pt-10 sm:flex-row
                       sm:justify-between md:pt-12`}>
        <Logo />
        <span className="text-[11px] font-medium text-black/40">
          © {new Date().getFullYear()} NutriGoal. Prototipe penelitian.
        </span>
      </div>

      <div className={`${TEPI} pointer-events-none mt-8 select-none overflow-hidden
                       md:mt-12`}>
        <div className="@container">
          <p className="w-full translate-y-[14%] whitespace-nowrap bg-gradient-to-b
                        from-black via-neutral-800 to-neutral-300 bg-clip-text
                        text-center text-[19.67cqw] font-extrabold leading-[0.72]
                        text-transparent">
            NutriGoal
          </p>
        </div>
      </div>
    </footer>
  );
}
