// Lê um array JSON de `dados` no stdin e escreve um array JSON de {assunto, html}.
const fs = require("fs");
const path = require("path");
const { montarEmail } = require(path.join(__dirname, "..", "..", "plugins", "fusopar", "skills", "fusopar-email", "assets", "email-fusopar.js"));

const lista = JSON.parse(fs.readFileSync(0, "utf-8"));
process.stdout.write(JSON.stringify(lista.map(montarEmail)));
