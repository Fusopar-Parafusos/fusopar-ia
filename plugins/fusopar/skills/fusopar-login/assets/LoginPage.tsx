/*
 * Modelo da tela de login Fusopar (Next.js App Router), tirado de
 * src/app/login/page.tsx do Portal RH. Troque os pontos marcados com TROCAR.
 * O desenho (classes, ordem dos blocos, textos de apoio) não muda.
 */
import Image from "next/image";
import { Lock } from "lucide-react";
import BiLogo from "@/components/BiLogo";
import fotoFundo from "./assets/parafusos-porca-arruela.webp";
import seloIndustria2025 from "./assets/gptw-industria-2025.svg";
import seloRioGrandeDoSul2025 from "./assets/gptw-rio-grande-do-sul-2025.svg";
import seloSerraGaucha2025 from "./assets/gptw-serra-gaucha-2025.svg";
import seloVarejo2025 from "./assets/gptw-varejo-2025.png";
import "./login.css";

/** Selos de premiação, do mais recente para o mais antigo. O alt repete o
 *  texto do selo, que é o que ele comunica. */
const PREMIOS = [
  {
    src: seloIndustria2025,
    alt: "Great Place To Work: Melhores Empresas Para Trabalhar, Indústria, Brasil 2025",
  },
  {
    src: seloRioGrandeDoSul2025,
    alt: "Great Place To Work: Melhores Empresas Para Trabalhar no Rio Grande do Sul, Brasil 2025",
  },
  {
    src: seloSerraGaucha2025,
    alt: "Great Place To Work: Melhores Empresas Para Trabalhar na Serra Gaúcha, Brasil 2025",
  },
  {
    src: seloVarejo2025,
    alt: "Great Place To Work: Melhores Empresas Para Trabalhar, Varejo, Brasil 2025",
  },
];

export default function LoginPage() {
  return (
    <main className="login dark">
      <section className="login__brand" aria-label="Fusopar Intelligence">
        <div className="login__photo-frame">
          <Image
            src={fotoFundo}
            alt=""
            fill
            preload
            sizes="(max-width: 899px) 100vw, 72vw"
            className="login__photo"
          />
        </div>

        <BiLogo className="login__logo" />

        <div className="login__intro">
          <div className="login__headline-group">
            {/* TROCAR: tipo do sistema, nome e frase de uma linha. */}
            <p className="login__eyebrow">Portal interno</p>
            <h1 className="login__headline">Portal RH</h1>
            <p className="login__lead">Pessoas, jornada, avaliações e resultados, em um só lugar.</p>
          </div>

          <div className="login__awards">
            <p className="login__awards-label">Reconhecimentos Great Place to Work · 2025</p>
            <ul className="login__seals">
              {PREMIOS.map((premio) => (
                <li key={premio.alt}>
                  <Image src={premio.src} alt={premio.alt} className="login__seal" />
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <div className="login__panel">
        <p className="login__company">Fusopar Parafusos</p>

        <div className="login__form">
          <header className="login__heading">
            <h2 className="login__title">Entrar</h2>
            <p className="login__text">Use a sua conta corporativa Microsoft da Fusopar.</p>
          </header>

          {/* TROCAR: ligar à autenticação que o projeto JÁ tem. Projeto sem
              login: references/autenticacao-entra.md (signIn("entra", ...)). */}
          <form action={entrar}>
            <button type="submit" className="login-btn">
              <MicrosoftMark />
              Entrar com Microsoft
            </button>
          </form>

          {/* TROCAR: quem pode entrar neste sistema. */}
          <p className="login__notice">
            <Lock aria-hidden className="mt-px size-5 shrink-0" />
            Acesso restrito a colaboradores com papel liberado pelo RH.
          </p>
        </div>

        <footer className="login__footer">
          <span>© {new Date().getFullYear()} Fusopar Parafusos</span>
          <span>Autenticação Microsoft Entra ID</span>
        </footer>
      </div>
    </main>
  );
}

async function entrar() {
  "use server";
  // TROCAR: chamada de login existente do projeto, ou a do Entra ID em
  // references/autenticacao-entra.md (com o ?trocar=1 depois de "Sair").
}

/** Símbolo de quatro quadrados do "Entrar com Microsoft", nas cores oficiais
 *  da Microsoft (marca de terceiro: não passa pelos tokens). */
function MicrosoftMark() {
  return (
    <svg viewBox="0 0 21 21" width="21" height="21" aria-hidden className="shrink-0">
      <rect x="1" y="1" width="9" height="9" fill="#F25022" />
      <rect x="11" y="1" width="9" height="9" fill="#7FBA00" />
      <rect x="1" y="11" width="9" height="9" fill="#00A4EF" />
      <rect x="11" y="11" width="9" height="9" fill="#FFB900" />
    </svg>
  );
}
