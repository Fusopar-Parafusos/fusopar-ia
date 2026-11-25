"use client";

/**
 * Megafone do cabeçalho (skill fusopar-megafone): reportar um erro ou sugerir
 * uma melhoria. Vira chamado de melhoria no Help-Desk da TI, em nome de quem
 * está logado, com a tela de onde veio.
 *
 * Só depende de React, lucide-react e de botao-chamado-ti.css (tokens da
 * fusopar-design-system). Usa <dialog> nativo: foco preso, Esc fecha e o foco
 * volta ao megafone. Projeto que já tem Modal e toast próprios pode trocar a
 * casca e manter o miolo (tipo + texto + enviar).
 */
import { useEffect, useId, useRef, useState, useTransition } from "react";
import { Bug, Lightbulb, Megaphone, X, type LucideIcon } from "lucide-react";
import {
  ROTULO_TIPO_CHAMADO_TI,
  TEXTO_MAXIMO,
  TEXTO_MINIMO,
  TIPOS_CHAMADO_TI,
  type TipoChamadoTi,
} from "@/lib/chamados-ti/regras";
import { enviarChamadoTi } from "./chamado-ti-actions";
import "./botao-chamado-ti.css";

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

/**
 * `className`: a classe dos outros ícones do cabeçalho (ex.: "hdr-btn"), para
 * o megafone ficar igual a eles.
 */
export function BotaoChamadoTi({ className = "hdr-btn" }: { className?: string }) {
  const [aberto, setAberto] = useState(false);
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
      {aberto && <JanelaChamadoTi aoFechar={() => setAberto(false)} />}
    </>
  );
}

type Enviado = { numero: string | null };

function JanelaChamadoTi({ aoFechar }: { aoFechar: () => void }) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const cliqueComecouFora = useRef(false);
  const idTitulo = useId();
  const [tipo, setTipo] = useState<TipoChamadoTi | null>(null);
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [descartar, setDescartar] = useState(false);
  const [enviado, setEnviado] = useState<Enviado | null>(null);
  const [enviando, startTransition] = useTransition();
  const caracteres = texto.trim().length;
  const pronto = tipo !== null && caracteres >= TEXTO_MINIMO;

  useEffect(() => {
    dialogo.current?.showModal();
  }, []);

  /** Com algo escrito, pergunta antes de jogar fora. */
  function tentarFechar() {
    if (enviando) return;
    if (!enviado && texto.trim() && !descartar) return setDescartar(true);
    dialogo.current?.close();
  }

  function enviar() {
    if (!pronto || enviando) return;
    setErro(null);
    startTransition(async () => {
      const r = await enviarChamadoTi({ tipo, texto, pagina: location.pathname + location.search });
      if (!r.ok) return setErro(r.erro);
      setEnviado({ numero: r.numero });
    });
  }

  return (
    <dialog
      ref={dialogo}
      className="megafone-janela"
      aria-labelledby={idTitulo}
      onClose={aoFechar}
      onCancel={(e) => {
        e.preventDefault();
        tentarFechar();
      }}
      onMouseDown={(e) => {
        cliqueComecouFora.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        // Fecha pelo fundo só se o clique começou nele (arrastar seleção não fecha).
        if (e.target === e.currentTarget && cliqueComecouFora.current) tentarFechar();
      }}
    >
      <header className="megafone-topo">
        <div>
          <h2 id={idTitulo}>Falar com a TI</h2>
          <p>Vira um chamado no Help-Desk em seu nome, com a tela em que você está.</p>
        </div>
        <button type="button" className="btn btn-ico-q" aria-label="Fechar" title="Fechar" onClick={tentarFechar}>
          <X aria-hidden size={16} />
        </button>
      </header>

      {enviado ? (
        <div className="megafone-corpo" role="status">
          <p className="megafone-feito">
            {enviado.numero ? `Chamado ${enviado.numero} aberto na TI.` : "Pedido registrado para a TI."}
          </p>
          <p className="megafone-ajuda">
            {enviado.numero
              ? "Você acompanha o andamento no Help-Desk."
              : "Ele chega ao Help-Desk em seu nome e você acompanha por lá."}
          </p>
        </div>
      ) : (
        <form
          className="megafone-corpo"
          onSubmit={(e) => {
            e.preventDefault();
            enviar();
          }}
        >
          <fieldset className="megafone-tipos">
            <legend>O que você quer fazer?</legend>
            {TIPOS_CHAMADO_TI.map((t) => {
              const { icone: Icone, resumo } = APARENCIA[t];
              return (
                <label key={t} className="megafone-tipo" data-tipo={t}>
                  <input type="radio" name="megafone-tipo" value={t} checked={tipo === t} onChange={() => setTipo(t)} />
                  <span className="megafone-selo" aria-hidden>
                    <Icone size={16} />
                  </span>
                  <span>
                    <strong>{ROTULO_TIPO_CHAMADO_TI[t]}</strong>
                    <small>{resumo}</small>
                  </span>
                </label>
              );
            })}
          </fieldset>

          <label className="megafone-campo">
            <span>{tipo ? APARENCIA[tipo].pergunta : "Descreva"}</span>
            <textarea
              rows={6}
              value={texto}
              maxLength={TEXTO_MAXIMO}
              placeholder={tipo ? APARENCIA[tipo].exemplo : "Escolha acima se é um erro ou uma sugestão."}
              onChange={(e) => {
                setTexto(e.target.value);
                setDescartar(false);
              }}
            />
            <span className="megafone-ajuda megafone-contagem">
              <span>{caracteres < TEXTO_MINIMO ? `Mínimo de ${TEXTO_MINIMO} caracteres.` : "A TI responde pelo Help-Desk."}</span>
              <span>
                {caracteres.toLocaleString("pt-BR")} / {TEXTO_MAXIMO.toLocaleString("pt-BR")}
              </span>
            </span>
          </label>

          {erro && (
            <p role="alert" className="megafone-erro">
              {erro}
            </p>
          )}
          {descartar && (
            <p role="alert" className="megafone-erro">
              Fechar agora descarta o que você escreveu.
            </p>
          )}
          <button type="submit" hidden />
        </form>
      )}

      <footer className="megafone-acoes">
        {enviado ? (
          <button type="button" className="btn btn-principal" onClick={() => dialogo.current?.close()} autoFocus>
            Fechar
          </button>
        ) : descartar ? (
          <>
            <button type="button" className="btn" onClick={() => setDescartar(false)}>
              Continuar escrevendo
            </button>
            <button type="button" className="btn megafone-descartar" onClick={() => dialogo.current?.close()}>
              Descartar
            </button>
          </>
        ) : (
          <>
            <button type="button" className="btn" onClick={tentarFechar} disabled={enviando}>
              Cancelar
            </button>
            <button
              type="button"
              className="btn btn-principal"
              onClick={enviar}
              disabled={enviando || !pronto}
              aria-busy={enviando}
            >
              {enviando ? "Enviando…" : "Enviar para a TI"}
            </button>
          </>
        )}
      </footer>
    </dialog>
  );
}
