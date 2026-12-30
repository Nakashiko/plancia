"""La pagina è divisa per argomento: sorgente.html ha la struttura e, al loro posto, i nomi dei pezzi. L'ordine degli script conta: girano come uno solo."""
import pathlib,re
def intera(q=pathlib.Path(__file__).parent):
    q=pathlib.Path(q); return re.sub(r'^\[\[([a-z]+\.(?:css|js))\]\]\n',lambda m:(q/m[1]).read_text('utf8'),(q/'sorgente.html').read_text('utf8'),flags=re.M)
