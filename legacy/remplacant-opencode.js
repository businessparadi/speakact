// SpeakAct : te remplacer dans OpenCode (docs/10). Pose dans .opencode/plugins/ a l'activation, retire a l'arret.
// Toutes les decisions sont prises par remplacant.py. Si ce programme ne repond pas, OpenCode te demande.
import { spawn } from "node:child_process"

const PYTHON = "@PYTHON@"
const SCRIPT = "@SCRIPT@"
// Lire et chercher suivent les reglages d'OpenCode. Tout le reste passe par la mission.
const LIBRES = new Set(["read", "glob", "grep", "list", "question", "skill", "subagent", "webfetch", "websearch", "execute", "external_directory", "opencode_list_mcp_resources", "opencode_read_mcp_resource"])

const HEURES_12 = 12 * 3600 * 1000 // attendre une reponse du telephone, sans bloquer OpenCode

function decider(quoi, duree = 90000) {
  return new Promise((fini) => {
    const non = () => fini({ garde: true })
    try {
      const p = spawn(PYTHON, ["-I", "-X", "utf8", SCRIPT, "opencode"], { windowsHide: true, stdio: ["pipe", "pipe", "ignore"] })
      const morceaux = []
      const limite = setTimeout(() => { p.kill(); non() }, duree)
      p.stdout.on("data", (b) => morceaux.push(b))
      p.on("error", () => { clearTimeout(limite); non() })
      p.on("close", () => { clearTimeout(limite); try { fini(JSON.parse(Buffer.concat(morceaux).toString("utf8"))) } catch { non() } })
      p.stdin.on("error", () => {})
      p.stdin.end(JSON.stringify(quoi))
    } catch { non() }
  })
}

export default {
  id: "speakact-remplacant",
  setup: async (ctx) => {
    const cwd = ctx.location.directory
    const acceptees = new Map() // appel d'outil -> commande acceptee
    const relances = new Set() // sessions que SpeakAct vient de faire continuer
    let vivant = true

    // La commande est verifiee avant l'autorisation, car c'est le seul moment ou elle peut etre reecrite.
    await ctx.tool.hook("execute.before", async (e) => {
      if (e.tool !== "shell" || e.codemode || typeof e.input?.command !== "string") return
      const powershell = /using (?:powershell|pwsh)/i.test(e.info?.description ?? "")
      const bash = /using (?:bash|sh|zsh|git bash)/i.test(e.info?.description ?? "")
      const r = await decider({ type: "commande", cwd, dossier: e.input.workdir ?? cwd, commande: e.input.command, windows: powershell, connu: powershell || bash })
      if (r.ok && r.commande) e.input = { ...e.input, command: r.commande }
      acceptees.set(e.id, r.ok ? "oui" : r.garde ? "attend" : "libre")
      if (acceptees.size > 500) acceptees.delete(acceptees.keys().next().value)
    })

    await ctx.permission.hook("evaluate", async (e) => {
      if (e.effect === "deny") return
      const etat = acceptees.get(e.source?.id)
      if (etat === "oui" && (e.action === "shell" || e.action === "external_directory")) { e.effect = "allow"; return }
      if (LIBRES.has(e.action) || etat === "libre") return
      const r = etat ? { garde: true } : await decider({ type: e.action === "edit" ? "fichier" : "autre", cwd, outil: e.action, fichiers: e.resources })
      if (r.ok) e.effect = "allow"
      else if (r.garde) { e.effect = "ask"; e.message = "SpeakAct te remplace sur ce projet et ne decide pas cela a ta place." }
    })

    await ctx.session.hook("prompt", (e) => { relances.delete(e.sessionID); decider({ type: "regle", cwd, session: e.sessionID }) })

    await ctx.session.hook("experimental.idle", async (e) => {
      try {
        const s = await ctx.session.get({ sessionID: e.sessionID })
        if (s.parentID || e.background.some((b) => b.sessionID === e.sessionID)) return
        const dernier = (await ctx.session.context({ sessionID: e.sessionID })).findLast((m) => m.type === "assistant")
        const texte = (dernier?.content ?? []).filter((c) => c.type === "text").map((c) => c.text).join("\n")
        const r = await decider({ type: "fin", cwd, texte, relance: relances.has(e.sessionID) })
        const continuer = (reponse) => { relances.add(e.sessionID); return ctx.session.synthetic({ sessionID: e.sessionID, text: reponse, description: "SpeakAct a repondu a ta place" }) }
        if (r.reponse) { await continuer(r.reponse); return }
        decider({ type: "attendre-fin", cwd, texte, session: e.sessionID }, HEURES_12).then((t) => t.reponse && continuer(t.reponse)).catch(() => {})
      } catch {}
    })

    ;(async () => {
      for await (const e of ctx.event.subscribe({ type: "form.created" })) {
        if (!vivant) return
        const f = e.data?.form ?? e.properties?.form
        if (e.type !== "form.created" || f?.metadata?.kind !== "question") continue
        decider({ type: "question", cwd, champs: f.fields })
          .then((r) => r.reponses ? r : decider({ type: "attendre-question", cwd, champs: f.fields, session: f.sessionID }, HEURES_12))
          .then((r) => r.reponses && ctx.session.form.reply({ sessionID: f.sessionID, formID: f.id, answer: r.reponses }))
          .catch(() => {})
      }
    })().catch(() => {})
    for (const type of ["form.replied", "form.cancelled"]) (async () => {
      for await (const e of ctx.event.subscribe({ type })) {
        if (!vivant) return
        const session = e.data?.sessionID ?? e.properties?.sessionID ?? e.data?.form?.sessionID
        if (e.type === type && session) decider({ type: "regle", cwd, session })
      }
    })().catch(() => {})
    return () => { vivant = false }
  },
}
