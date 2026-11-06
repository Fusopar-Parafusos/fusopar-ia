# Fixtures

Os projetos de teste **não** são armazenados aqui. Cada cenário é construído em
um diretório temporário (`tempfile.mkdtemp`) durante o teste e removido no
`tearDown`.

Motivo: os cenários precisam conter valores com aparência de token, chave privada
e URL com credencial. Gravá-los em arquivos versionados faria a própria skill ser
sinalizada por scanners de segredo (e pelo `audit_repository.py`) e criaria risco
de cópia acidental. Os valores sintéticos são montados por concatenação em tempo
de execução, dentro dos arquivos de teste.

Consequência verificada por `TestFixturesUntouched`: rodar a auditoria sobre o
diretório da própria skill não altera nenhum arquivo, e nenhum valor sintético
aparece integralmente na saída.

Este diretório existe apenas para documentar essa decisão e para receber, no
futuro, fixtures que sejam seguras de versionar (por exemplo, um `.gitignore` de
referência sem qualquer valor sensível).
