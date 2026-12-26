"""Um Ollama de mentira pros testes do chat: responde na hora, sem placa nem modelo. fala: o que ele "escreve" (texto ou função do pedido)."""
import http.server, json, re, threading

class Falso:
    def __init__(s, fala=None):
        s.fala, s.pedidos, s.juiz, s.serve, s.pausa = fala, [], "SIM", "SIM", 0; s.ferramenta = None; s.parte = "SIM"; s.pontas = "{}"; s.plano = s.critica = ""; s.cabeca = "Acho que é isso."; eu = s
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self): b = b'{"models": []}'; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); eu.pedidos.append(json.loads(json.dumps(d))); self.send_response(200); self.end_headers()
                if d.get("tools") and eu.ferramenta: self.wfile.write(json.dumps({"message": {"content": "", **eu.ferramenta(d)}, "done": True}).encode()); return
                t = eu.responde(d)
                if not d.get("stream"): self.wfile.write(json.dumps({"message": {"content": t}, "done": True}).encode()); return
                import time
                try:
                    for p in re.findall(r"\S+\s*|\s+", t): self.wfile.write(json.dumps({"message": {"content": p}}).encode() + b"\n"); self.wfile.flush(); time.sleep(eu.pausa)
                    self.wfile.write(b'{"message": {"content": ""}, "done": true}\n')
                except OSError: pass
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); s.srv.daemon_threads = True; s.url = f"http://127.0.0.1:{s.srv.server_address[1]}"; threading.Thread(target=s.srv.serve_forever, args=(0.02,), daemon=True).start()
    def fecha(s): s.srv.shutdown(); s.srv.server_close()
    def responde(s, d):
        import chat
        sis = d["messages"][0]["content"]; ult = d["messages"][-1]["content"]
        if sis == chat.JUIZ: return s.juiz(ult) if callable(s.juiz) else s.juiz
        if sis.startswith(chat.SIS_CABECA): return s.cabeca(d) if callable(s.cabeca) else s.cabeca
        if sis == chat.RESPONDEU: return s.parte(ult) if callable(s.parte) else s.parte
        if sis == chat.PONTAS: return s.pontas
        if sis == chat.RESPONDE: return s.serve(ult) if callable(s.serve) else s.serve
        if sis == chat.BUSCA_SIS: p = ult.rsplit("Pergunta: ", 1)[-1]; return json.dumps({"pt": p, "en": "", "assunto": ""}, ensure_ascii=False)
        if sis.startswith("Divida o pedido"): return s.plano
        if sis.startswith("Você revisa o trabalho"): return s.critica or "OK"
        if sis == chat.RESUME_FATO: return "Você " + re.sub(r"(?i)^(?:eu )", "", ult)
        if callable(s.fala): return s.fala(d)
        if s.fala is not None: return s.fala
        f = re.search(r'<fonte n="(\d+)"[^>]*>\n(.+?)[.\n]', sis, re.S)  # padrão: repete a primeira frase da primeira fonte
        return f"{f.group(2)} [{f.group(1)}]." if f else "Beleza, tô aqui. **Teste** com `código`:\n\n- um\n- dois\n\n```python\nprint('oi')\n```"
