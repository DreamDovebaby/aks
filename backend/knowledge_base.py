import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from dotenv import load_dotenv

load_dotenv()

DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "docs")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "chroma_db")

def get_vectorstore():
    # 如果已存在向量库则直接加载
    if os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR):
        print("加载已有向量数据库...")
        embeddings = HuggingFaceEmbeddings(
            model_name="paraphrase-multilingual-MiniLM-L12-v2"
        )
        return Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=embeddings
        )

    print("首次创建向量数据库...")
    documents = []
    for filename in os.listdir(DOCS_DIR):
        filepath = os.path.join(DOCS_DIR, filename)
        if filename.endswith(".txt"):
            loader = TextLoader(filepath, encoding="utf-8")
            documents.extend(loader.load())
        # 后续如有 PDF 可在此扩展

    if not documents:
        raise FileNotFoundError(f"在 {DOCS_DIR} 中没有找到任何文档")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
    )
    splits = text_splitter.split_documents(documents)
    print(f"文档已分割为 {len(splits)} 个片段")

    embeddings = HuggingFaceEmbeddings(
        model_name="paraphrase-multilingual-MiniLM-L12-v2"
    )
    vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=embeddings,
        persist_directory=CHROMA_DIR
    )
    print("向量数据库创建成功")
    return vectorstore

if __name__ == "__main__":
    # 首次运行时手动执行此脚本来初始化向量库
    vs = get_vectorstore()
    print("初始化完成，向量库已保存到", CHROMA_DIR)
