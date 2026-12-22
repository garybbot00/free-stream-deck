# Contributing

Thanks for checking out **Free Stream Deck** ([garybbot00/free-stream-deck](https://github.com/garybbot00/free-stream-deck))! Contributions, bug reports, and ideas are welcome.

## How to Contribute

1. Fork [https://github.com/garybbot00/free-stream-deck](https://github.com/garybbot00/free-stream-deck) and create a new branch (`git checkout -b feature/my-action`).
2. Keep `server.py` **zero-dependency** (Python standard library only) so anyone on Windows can run it without `pip install`.
3. Keep `.bat` files strictly **pure ASCII** with **Windows CRLF (`\r\n`)** line endings to avoid CMD mojibake on Korean/non-English Windows locales.
4. Never commit your personal `config.json` (it is already listed in `.gitignore`). Update `config.example.json` if you add a new setting.
5. Open a Pull Request describing what you added or fixed.

## Adding Custom Actions or Themes

- **Custom PC Actions:** Add a handler inside `execute_action()` in `server.py`, then add a matching tile preset inside `ADD_PRESETS` in `static/index.html`.
- **Custom Themes:** Add a `[data-theme="..."]` CSS block in `static/index.html` and add its button to the Settings drawer.
