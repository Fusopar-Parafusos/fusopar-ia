"use client";

/**
 * Megafone do cabeçalho (skill fusopar-megafone): reportar um erro ou sugerir
 * uma melhoria. Vira chamado (bug ou melhoria) no Help-Desk da TI, em nome de quem
 * está logado, com a tela de onde veio.
 *
 * Igual ao do Portal RH: mesma janela, mesmos textos, mesmo jeito de fechar
 * (Esc, X, Cancelar ou clique no fundo) e, depois de enviar, a janela fecha e
 * um aviso aparece no canto da tela.
 *
 * Só depende de React, lucide-react e de botao-chamado-ti.css (tokens da
 * fusopar-design-system). Usa <dialog> nativo: foco preso, Esc fecha e o foco
 * volta ao megafone.
 *
 * `avisar`: o toast do projeto. Com sonner (como no Portal RH):
 *   <BotaoChamadoTi avisar={(titulo, descricao) => toast.success(titulo, { description: descricao })} />
 * Sem `avisar`, usa o aviso próprio deste arquivo, no mesmo desenho.
 */
import { useEffect, useId, useRef, useState, useTransition } from "react";
import { Bug, CircleCheck, Lightbulb, Megaphone, type LucideIcon } from "lucide-react";
import {
  ROTULO_TIPO_CHAMADO_TI,
  TEXTO_MAXIMO,
  TEXTO_MINIMO,
  TIPOS_CHAMADO_TI,
  type TipoChamadoTi,
} from "@/lib/chamados-ti/regras";
import { enviarChamadoTi } from "./chamado-ti-actions";
import "./botao-chamado-ti.css";

type Avisar = (titulo: string, descricao: string) => void;

const APARENCIA: Record<TipoChamadoTi, { icone: LucideIcon; resumo: string; exemplo: string; pergunta: string }> = {
  ERRO: {
    icone: Bug,
    resumo: "Algo não funciona ou está errado no sistema",
    exemplo: "O que você fez, o que aconteceu e o que esperava. Ex.: cliquei em Exportar e a página ficou em branco.",
    pergunta: "O que aconteceu?",
  },
  MELHORIA: {
    icone: Lightbulb,
    resumo: "Uma ideia para o sistema ficar melhor",
    exemplo: "O que você gostaria e por quê. Ex.: um filtro por filial nesta tabela.",
    pergunta: "Qual é a sua ideia?",
  },
};

/** Tempo do aviso na tela, igual ao do Portal RH (barra que esvazia). */
const AVISO_MS = 4000;
/** Duração da saída da janela (casa com o CSS). */
const SAIDA_MS = 150;

/**
 * `className`: a classe dos outros ícones do cabeçalho (ex.: "hdr-btn"), para
 * o megafone ficar igual a eles.
 */
export function BotaoChamadoTi({ className = "hdr-btn", avisar }: { className?: string; avisar?: Avisar }) {
  const [aberto, setAberto] = useState(false);
  const [aviso, setAviso] = useState<{ titulo: string; descricao: string; chave: number } | null>(null);
  const mostrar: Avisar = avisar ?? ((titulo, descricao) => setAviso({ titulo, descricao, chave: Date.now() }));

  return (
    <>
      <button
        type="button"
        aria-label="Falar com a TI: reportar erro ou sugerir melhoria"
        title="Reportar erro ou sugerir melhoria"
        data-tour="megafone"
        onClick={() => setAberto(true)}
        className={`${className} megafone-botao`}
      >
        <Megaphone aria-hidden size={18} />
      </button>
      {aberto && <JanelaChamadoTi aoFechar={() => setAberto(false)} avisar={mostrar} />}
      {aviso && <AvisoMegafone key={aviso.chave} {...aviso} aoSumir={() => setAviso(null)} />}
    </>
  );
}

function JanelaChamadoTi({ aoFechar, avisar }: { aoFechar: () => void; avisar: Avisar }) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const cliqueComecouFora = useRef(false);
  const idTitulo = useId();
  const idDescricao = useId();
  const [tipo, setTipo] = useState<TipoChamadoTi | null>(null);
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [saindo, setSaindo] = useState(false);
  const [enviando, startTransition] = useTransition();
  const caracteres = texto.trim().length;
  const pronto = tipo !== null && caracteres >= TEXTO_MINIMO;

  useEffect(() => {
    dialogo.current?.showModal();
  }, []);

  function fechar() {
    if (saindo) return;
    const semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (semMovimento) return dialogo.current?.close();
    setSaindo(true);
    window.setTimeout(() => dialogo.current?.close(), SAIDA_MS);
  }

  function enviar() {
    if (!pronto || enviando) return;
    setErro(null);
    startTransition(async () => {
      const r = await enviarChamadoTi({ tipo, texto, pagina: location.pathname + location.search });
      if (!r.ok) return setErro(r.erro);
      avisar(
        r.numero ? `Chamado ${r.numero} aberto na TI.` : "Pedido registrado para a TI.",
        r.numero
          ? "Você acompanha o andamento no Help-Desk."
          : "Ele chega ao Help-Desk em seu nome e você acompanha por lá."
      );
      fechar();
    });
  }

  return (
    <dialog
      ref={dialogo}
      className="megafone-janela"
      data-saindo={saindo || undefined}
      aria-labelledby={idTitulo}
      aria-describedby={idDescricao}
      onClose={aoFechar}
      onCancel={(e) => {
        e.preventDefault();
        fechar();
      }}
      onPointerDown={(e) => {
        cliqueComecouFora.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        // Fecha pelo fundo só se o clique começou nele (arrastar seleção não fecha).
        if (e.target === e.currentTarget && cliqueComecouFora.current) fechar();
        cliqueComecouFora.current = false;
      }}
    >
      <div className="megafone-painel">
        <header className="megafone-topo">
          <div>
            <h2 id={idTitulo}>Falar com a TI</h2>
            <p id={idDescricao}>Vira um chamado no Help-Desk em seu nome, com a tela em que você está.</p>
          </div>
          <button type="button" className="megafone-fechar" aria-label="Fechar" onClick={fechar}>
            <svg width="14" height="14" viewBox="0 0 256 256" fill="none" aria-hidden="true">
              <line x1="200" y1="56" x2="56" y2="200" stroke="currentColor" strokeWidth="16" strokeLinecap="round" />
              <line x1="200" y1="200" x2="56" y2="56" stroke="currentColor" strokeWidth="16" strokeLinecap="round" />
            </svg>
          </button>
        </header>

        <div className="megafone-corpo">
          <form
            className="megafone-form"
            onSubmit={(e) => {
              e.preventDefault();
              enviar();
            }}
          >
            <fieldset className="megafone-tipos">
              <legend>O que você quer fazer?</legend>
              <div className="megafone-tipos-grade">
                {TIPOS_CHAMADO_TI.map((t) => {
                  const { icone: Icone, resumo } = APARENCIA[t];
                  return (
                    <label key={t} className="megafone-tipo" data-tipo={t}>
                      <input
                        type="radio"
                        name="megafone-tipo"
                        value={t}
                        checked={tipo === t}
                        onChange={() => setTipo(t)}
                      />
                      <span className="megafone-selo">
                        <Icone aria-hidden size={16} />
                      </span>
                      <span className="megafone-tipo-texto">
                        <span className="megafone-tipo-nome">{ROTULO_TIPO_CHAMADO_TI[t]}</span>
                        <span className="megafone-tipo-resumo">{resumo}</span>
                      </span>
                    </label>
                  );
                })}
              </div>
            </fieldset>

            <div className="megafone-campo">
              <label htmlFor={`${idTitulo}-texto`}>{tipo ? APARENCIA[tipo].pergunta : "Descreva"}</label>
              <textarea
                id={`${idTitulo}-texto`}
                rows={6}
                value={texto}
                maxLength={TEXTO_MAXIMO}
                placeholder={tipo ? APARENCIA[tipo].exemplo : "Escolha acima se é um erro ou uma sugestão."}
                onChange={(e) => setTexto(e.target.value)}
                aria-describedby={`${idTitulo}-ajuda`}
              />
              <span id={`${idTitulo}-ajuda`} className="megafone-ajuda">
                <span>{caracteres < TEXTO_MINIMO ? `Mínimo de ${TEXTO_MINIMO} caracteres.` : "A TI responde pelo Help-Desk."}</span>
                <span className="megafone-contagem">
                  {caracteres.toLocaleString("pt-BR")} / {TEXTO_MAXIMO.toLocaleString("pt-BR")}
                </span>
              </span>
            </div>

            {erro && (
              <p role="alert" className="megafone-erro">
                {erro}
              </p>
            )}
            <button type="submit" hidden />
          </form>
        </div>

        <footer className="megafone-acoes">
          <button type="button" className="megafone-btn megafone-btn--ghost" onClick={fechar} disabled={enviando}>
            Cancelar
          </button>
          <button
            type="button"
            className="megafone-btn megafone-btn--primary"
            onClick={enviar}
            disabled={enviando || !pronto}
            aria-busy={enviando || undefined}
          >
            {enviando ? "Enviando…" : "Enviar para a TI"}
          </button>
        </footer>
      </div>
    </dialog>
  );
}

/** Aviso no canto da tela, no desenho do toast do Portal RH (sonner). */
function AvisoMegafone({ titulo, descricao, aoSumir }: { titulo: string; descricao: string; aoSumir: () => void }) {
  const [pausado, setPausado] = useState(false);
  const restante = useRef(AVISO_MS);
  const inicio = useRef(0);

  useEffect(() => {
    if (pausado) return;
    inicio.current = Date.now();
    const id = window.setTimeout(aoSumir, restante.current);
    return () => {
      window.clearTimeout(id);
      restante.current -= Date.now() - inicio.current;
    };
  }, [pausado, aoSumir]);

  return (
    <div className="megafone-aviso-area" role="status" aria-live="polite">
      <div
        className="megafone-aviso"
        data-pausado={pausado || undefined}
        onMouseEnter={() => setPausado(true)}
        onMouseLeave={() => setPausado(false)}
      >
        <CircleCheck aria-hidden size={16} className="megafone-aviso-icone" />
        <div>
          <p className="megafone-aviso-titulo">{titulo}</p>
          <p className="megafone-aviso-descricao">{descricao}</p>
        </div>
      </div>
    </div>
  );
}
