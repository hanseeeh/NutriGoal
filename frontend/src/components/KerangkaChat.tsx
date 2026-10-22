const POLA_RUANG = [
  { dari: "asisten" as const, baris: ["92%", "78%", "60%"] },
  { dari: "pengguna" as const, baris: ["64%"] },
  { dari: "asisten" as const, baris: ["88%", "70%"] },
  { dari: "pengguna" as const, baris: ["46%"] },
  { dari: "asisten" as const, baris: ["90%", "82%", "55%"] },
];

function Gelembung({ dari, baris }:
  { dari: "pengguna" | "asisten"; baris: string[] }) {
  const pengguna = dari === "pengguna";
  return (
    <div className={pengguna ? "flex justify-end" : "flex justify-start"}>
      <div className={`w-[78%] max-w-[420px] space-y-2.5 rounded-2xl px-4 py-3.5 ${
        pengguna ? "bg-neutral-200" : "bg-neutral-100"}`}>
        {baris.map((lebar, i) => (
          <span key={i} className="kerangka block h-3 rounded-full"
            style={{ width: lebar }} />
        ))}
      </div>
    </div>
  );
}

export function KerangkaBalasan() {
  return <Gelembung dari="asisten" baris={["90%", "76%", "52%"]} />;
}

export default function KerangkaChat() {
  return (
    <div className="space-y-3" aria-hidden>
      {POLA_RUANG.map(({ dari, baris }, i) => (
        <Gelembung key={i} dari={dari} baris={baris} />
      ))}
    </div>
  );
}
