from RAG.rag.ingestion.embedder import get_vector
from RAG.rag.ingestion.repository import get_similar_chunks

# query = "Я пропустил занятие. Можно ли получить запись и когда ее предоставят?"
query = "Сколько недель длится курс Джаваскрипта и по каким дням он проходит?"
# query = "Какие условия нужно выполнить для получения сертификата?"
# query = "Я свободен только по вечерам. Когда проходят занятия по Пайтону?"
# query = "Можно ли оплатить обучение картой и за какой период вносится оплата?"
# query = "Какие сведения нужно передать для записи на курс?"

vector = get_vector(query)
chunks = get_similar_chunks(vector, top_k=4)
for text, score in chunks:
 print(f"{score:.3f} | {text}")



