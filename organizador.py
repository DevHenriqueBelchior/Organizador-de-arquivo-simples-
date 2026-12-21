"""Organiza os arquivos de uma pasta em subpastas por tipo.

Uso:
  python organizador.py PASTA             # só mostra o que seria feito
  python organizador.py PASTA --aplicar   # move os arquivos
  python organizador.py PASTA --desfazer  # reverte a última organização
"""
import argparse
import json
import shutil
from pathlib import Path

CATEGORIAS = {
    "Imagens": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"},
    "Documentos": {".pdf", ".doc", ".docx", ".txt", ".odt", ".md"},
    "Planilhas": {".xls", ".xlsx", ".csv", ".ods"},
    "Apresentacoes": {".ppt", ".pptx", ".odp"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
    "Audios": {".mp3", ".wav", ".flac", ".ogg", ".m4a"},
    "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Codigo": {".py", ".js", ".html", ".css", ".java", ".sql", ".json"},
    "Programas": {".exe", ".msi", ".jar", ".apk"},
}
HISTORICO = ".organizador_historico.json"


def categoria(arquivo: Path) -> str:
    extensao = arquivo.suffix.lower()
    for nome, extensoes in CATEGORIAS.items():
        if extensao in extensoes:
            return nome
    return "Outros"


def destino_livre(destino: Path, reservados: set) -> Path:
    """Evita sobrescrever: foto.jpg -> foto (1).jpg."""
    candidato, i = destino, 1
    while candidato.exists() or candidato in reservados:
        candidato = destino.with_name(f"{destino.stem} ({i}){destino.suffix}")
        i += 1
    return candidato


def planejar(pasta: Path) -> list:
    plano, reservados = [], set()
    este_script = Path(__file__).resolve()
    for item in sorted(pasta.iterdir()):
        # ignora pastas, arquivos ocultos, atalhos simbólicos e o próprio script
        if not item.is_file() or item.is_symlink() or item.name.startswith("."):
            continue
        if item.resolve() == este_script:
            continue
        destino = destino_livre(pasta / categoria(item) / item.name, reservados)
        reservados.add(destino)
        plano.append((item, destino))
    return plano


def organizar(pasta: Path, aplicar: bool) -> None:
    plano = planejar(pasta)
    if not plano:
        print("Nada para organizar.")
        return

    for origem, destino in plano:
        print(f"{origem.name} -> {destino.relative_to(pasta)}")

    if not aplicar:
        print(f"\nSimulação: {len(plano)} arquivo(s). Use --aplicar para mover.")
        return

    historico = pasta / HISTORICO
    movidos = []
    for origem, destino in plano:
        try:
            destino.parent.mkdir(exist_ok=True)
            shutil.move(origem, destino)
        except OSError as erro:
            print(f"Erro em {origem.name}: {erro}")
            continue
        movidos.append([origem.name, str(destino.relative_to(pasta))])
        # salva a cada arquivo, para poder desfazer mesmo se interromper
        historico.write_text(json.dumps(movidos), encoding="utf-8")
    print(f"\n{len(movidos)} arquivo(s) movido(s).")


def desfazer(pasta: Path) -> None:
    historico = pasta / HISTORICO
    if not historico.exists():
        print("Não há nada para desfazer.")
        return

    pendentes = []
    for nome, relativo in json.loads(historico.read_text(encoding="utf-8")):
        origem, atual = pasta / nome, pasta / relativo
        if not atual.exists() or origem.exists():
            print(f"Não foi possível restaurar: {nome}")
            pendentes.append([nome, relativo])
            continue
        shutil.move(atual, origem)
        print(f"Restaurado: {nome}")

    if pendentes:
        historico.write_text(json.dumps(pendentes), encoding="utf-8")
    else:
        historico.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="Organiza arquivos por tipo.")
    parser.add_argument("pasta", type=Path)
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--aplicar", action="store_true")
    grupo.add_argument("--desfazer", action="store_true")
    args = parser.parse_args()

    pasta = args.pasta.expanduser().resolve()
    if not pasta.is_dir():
        parser.error(f"pasta não encontrada: {pasta}")

    if args.desfazer:
        desfazer(pasta)
    else:
        organizar(pasta, args.aplicar)


if __name__ == "__main__":
    main()
