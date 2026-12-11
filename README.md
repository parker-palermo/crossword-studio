# Crossword Studio

A local-first application for constructing, editing, generating,
solving, and publishing crossword puzzles.

## Planned Features

- Interactive crossword grid editor
- Custom grid dimensions
- Automatic Across and Down numbering
- Integrated clue editor
- Crossword structure validation
- Automatic crossword construction
- Dictionary-based grid filling
- CSV and JSON import and export
- Local puzzle library
- Custom cell colors and highlighting
- Circles, rebuses, and thematic elements
- Printable PDF puzzles and answer keys
- Interactive solving mode
- Optional AI-assisted clue writing

## Architecture

- Frontend: React and TypeScript
- Backend: Python and FastAPI
- Persistence: SQLite
- PDF generation: ReportLab
- Testing: Pytest and Vitest

## Project Status

Under active development.

## Development Setup

```sh
conda env create -f environment.yml
conda activate crossword-studio
```

## Testing

```sh
bash scripts/check.sh
```

## Author

Parker Palermo
