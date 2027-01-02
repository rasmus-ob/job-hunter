import { useEffect, type CSSProperties } from "react";

const PIECES = 36;
const SHOWN_MS = 7000;

type Props = { title: string; onClose: () => void };

/** A short party when a CV and a letter are ready. */
export function Celebration({ title, onClose }: Props) {
  useEffect(() => {
    const timer = setTimeout(onClose, SHOWN_MS);
    return () => clearTimeout(timer);
  }, [onClose]);

  return (
    <div className="celebration" role="status">
      <div className="confetti" aria-hidden="true">
        {Array.from({ length: PIECES }, (_, index) => (
          <i key={index} style={piece(index)} />
        ))}
      </div>
      <p>
        <strong>CV och brev är klara</strong>
        {title}
      </p>
      <a href="#/ansokningar" onClick={onClose}>
        Läs dem
      </a>
    </div>
  );
}

/** Spread the pieces like a fan. The numbers only have to look random. */
function piece(index: number): CSSProperties {
  const angle = Math.PI * (index / (PIECES - 1));
  const distance = 9 + ((index * 7) % 11);
  return {
    "--x": `${Math.cos(angle) * distance * 1.4}rem`,
    "--y": `${-Math.sin(angle) * distance}rem`,
    "--turn": `${(index * 137) % 720}deg`,
    animationDelay: `${(index % 5) * 30}ms`,
  } as CSSProperties;
}
