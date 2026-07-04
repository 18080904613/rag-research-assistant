"""
RAG研究领域配置管理
维护RAG子方向、学术等级、会议/期刊列表等可配置项
"""

# ============================================================
# RAG 子方向定义
# ============================================================
RAG_SUB_DIRECTIONS = {
    "Retrieval-Augmented Generation": {
        "keywords": ["retrieval augmented generation", "RAG", "retrieval-augmented"],
        "description": "检索增强生成基础研究"
    },
    "Graph RAG": {
        "keywords": ["graph rag", "graph retrieval", "knowledge graph rag", "graph-based rag",
                      "graph enhanced retrieval", "graph augmented"],
        "description": "基于图结构的检索增强生成"
    },
    "Agentic RAG": {
        "keywords": ["agentic rag", "agent rag", "agent-based retrieval", "llm agent retrieval",
                      "tool-augmented rag", "agent augmented generation"],
        "description": "智能体驱动的检索增强生成"
    },
    "Multi-hop RAG": {
        "keywords": ["multi-hop rag", "multi-hop retrieval", "multi step rag", "iterative retrieval",
                      "recursive retrieval", "chain of retrieval"],
        "description": "多跳推理检索增强生成"
    },
    "Adaptive RAG": {
        "keywords": ["adaptive rag", "adaptive retrieval", "dynamic retrieval", "self-rag",
                      "corrective rag", "crag", "active retrieval"],
        "description": "自适应检索增强生成"
    },
    "Multimodal RAG": {
        "keywords": ["multimodal rag", "multi-modal rag", "visual rag", "image rag",
                      "video rag", "vision language rag"],
        "description": "多模态检索增强生成"
    },
    "RAG Evaluation": {
        "keywords": ["rag evaluation", "rag benchmark", "rag assessment", "evaluation rag",
                      "rag metric", "retrieval evaluation", "faithfulness evaluation"],
        "description": "RAG系统评估与基准测试"
    },
    "Evidence Selection": {
        "keywords": ["evidence selection", "evidence retrieval", "evidence extraction",
                      "passage selection", "document selection", "relevant evidence"],
        "description": "证据选择与相关性判断"
    },
    "Retrieval Diversity": {
        "keywords": ["retrieval diversity", "diverse retrieval", "diversity retrieval",
                      "diverse evidence", "diverse document"],
        "description": "检索结果多样性"
    },
    "Query Rewriting": {
        "keywords": ["query rewriting", "query reformulation", "query expansion",
                      "query transformation", "query decomposition", "query refinement"],
        "description": "查询重写与优化"
    },
    "Reranking": {
        "keywords": ["reranking", "re-ranking", "cross-encoder", "passage reranking",
                      "document reranking", "retrieval reranking", "listwise reranking"],
        "description": "检索结果重排序"
    },
    "Hallucination Mitigation": {
        "keywords": ["hallucination", "faithfulness", "factuality", "factual consistency",
                      "hallucination detection", "fact verification", "grounding"],
        "description": "幻觉检测与缓解"
    },
    "Long Context RAG": {
        "keywords": ["long context rag", "long document rag", "long-range rag",
                      "extended context", "long context retrieval"],
        "description": "长上下文检索增强生成"
    },
    "Lightweight RAG": {
        "keywords": ["lightweight rag", "efficient rag", "small rag", "compact rag",
                      "edge rag", "on-device rag"],
        "description": "轻量级/高效RAG"
    },
    "Knowledge Graph RAG": {
        "keywords": ["knowledge graph", "knowledge enhanced", "structured knowledge",
                      "kg-enhanced", "knowledge-augmented"],
        "description": "知识图谱增强RAG"
    },
    "Hybrid RAG": {
        "keywords": ["hybrid rag", "hybrid retrieval", "sparse dense retrieval",
                      "hybrid search", "ensemble retrieval"],
        "description": "混合检索增强生成"
    },
}

# 构建RAG关键词集合（用于快速匹配）
_RAG_KEYWORDS_GLOBAL = set()
for direction_info in RAG_SUB_DIRECTIONS.values():
    for kw in direction_info["keywords"]:
        _RAG_KEYWORDS_GLOBAL.add(kw.lower())


def is_rag_related(title: str, abstract: str, categories: str = "") -> tuple:
    """
    判断论文是否属于RAG领域
    返回 (是否RAG相关, 信心分数, 匹配的子方向列表)
    """
    text = f"{title} {abstract} {categories}".lower()
    score = 0
    matched_directions = []

    # 核心RAG关键词（强匹配）
    core_keywords = ["retrieval augmented generation", "retrieval-augmented generation",
                     "retrieval augmented", "retrieval-augmented"]
    for kw in core_keywords:
        if kw in text:
            score += 3
            if "Retrieval-Augmented Generation" not in matched_directions:
                matched_directions.append("Retrieval-Augmented Generation")

    # 子方向匹配
    for direction, info in RAG_SUB_DIRECTIONS.items():
        for kw in info["keywords"]:
            if kw.lower() in text:
                score += 1
                if direction not in matched_directions:
                    matched_directions.append(direction)
                break  # 每个方向只计一次

    # 必须在标题或摘要中包含 retrieval 相关关键词才算RAG相关
    is_rag = score >= 1

    return is_rag, min(score, 10), matched_directions


# ============================================================
# 学术等级定义
# ============================================================

# CCF推荐会议列表 (2022版)
CCF_A_CONFERENCES = [
    "AAAI", "NeurIPS", "ICML", "IJCAI", "ACL", "CVPR", "ICCV", "SIGIR",
    "WWW", "SIGMOD", "VLDB", "KDD", "SIGGRAPH", "STOC", "FOCS", "OSDI",
    "SOSP", "PLDI", "POPL", "MOBICOM", "SIGCOMM", "CRYPTO", "CCS", "IEEE S&P",
]

CCF_B_CONFERENCES = [
    "EMNLP", "NAACL", "COLING", "CIKM", "WSDM", "ECIR", "ICDM",
    "ECML-PKDD", "ICLR", "UAI", "AISTATS", "ICRA", "IROS", "ICDE",
    "PODS", "DAC", "ICCAD", "EMSOFT", "RTSS", "RTAS", "ISCA", "MICRO",
    "HPCA", "SC", "Middleware", "ICPP", "IPDPS", "ICSE", "FSE", "ASE",
    "ISSTA", "FM", "ICNP", "ICDCS", "INFOCOM", "SECON", "IPSN", "MobiSys",
    "SenSys", "CoNEXT", "NDSS", "ESORICS", "RAID", "ACSAC",
]

CCF_C_CONFERENCES = [
    "NLPCC", "CCL", "AIRS", "ADMA", "PAKDD", "ICANN", "IJCNN",
    "ICTAI", "GECCO", "COLT", "ALT", "KR", "NMR", "TIME", "ICAPS",
    "FOSSACS", "CSL", "TACAS", "VMCAI", "CONCUR", "SPIN", "LICS",
    "CSF", "FC", "TrustCom", "SEC", "ASIACCS", "WiSec", "SACMAT",
    "DRM", "DBSec", "SOUPS", "IH&MMSec",
]

# 顶级期刊
TOP_JOURNALS = [
    "Nature", "Science", "Nature Machine Intelligence", "Nature Communications",
    "Science Advances", "PNAS", "Cell",
]

CCF_A_JOURNALS = [
    "IEEE Transactions on Pattern Analysis and Machine Intelligence",
    "IEEE Transactions on Knowledge and Data Engineering",
    "ACM Computing Surveys",
    "Journal of Machine Learning Research",
    "Artificial Intelligence",
    "IEEE Transactions on Information Theory",
    "IEEE Transactions on Neural Networks and Learning Systems",
    "International Journal of Computer Vision",
    "ACM Transactions on Graphics",
    "IEEE Transactions on Information Forensics and Security",
    "Journal of Cryptology",
    "IEEE/ACM Transactions on Networking",
    "IEEE Transactions on Parallel and Distributed Systems",
    "ACM Transactions on Computer Systems",
    "IEEE Transactions on Software Engineering",
    "ACM Transactions on Programming Languages and Systems",
    "ACM Transactions on Database Systems",
    "IEEE Transactions on Computers",
    "ACM Transactions on Information Systems",
    "IEEE Transactions on Visualization and Computer Graphics",
]

CCF_B_JOURNALS = [
    "Machine Learning",
    "Neural Networks",
    "Pattern Recognition",
    "IEEE Transactions on Cybernetics",
    "ACM Transactions on Intelligent Systems and Technology",
    "Data Mining and Knowledge Discovery",
    "IEEE Transactions on Services Computing",
    "IEEE Transactions on Multimedia",
    "IEEE Transactions on Audio, Speech and Language Processing",
    "Neurocomputing",
    "Information Sciences",
    "Journal of Computer Science and Technology",
    "IEEE Transactions on Dependable and Secure Computing",
    "IEEE Transactions on Mobile Computing",
    "ACM Transactions on Sensor Networks",
    "Computer Networks",
    "IEEE Transactions on Cloud Computing",
    "IEEE Transactions on Big Data",
    "ACM Transactions on Knowledge Discovery from Data",
    "IEEE Transactions on Emerging Topics in Computing",
    "Empirical Software Engineering",
    "Automated Software Engineering",
    "Requirements Engineering",
    "Software and Systems Modeling",
    "Journal of Systems and Software",
    "Information and Software Technology",
    "IEEE Transactions on Reliability",
    "Science of Computer Programming",
    "Software Testing, Verification and Reliability",
    "Formal Aspects of Computing",
    "Journal of Functional Programming",
    "Software: Practice and Experience",
    "Computer Speech and Language",
    "Computational Linguistics",
    "Journal of Artificial Intelligence Research",
]

CCF_C_JOURNALS = [
    "Neural Processing Letters",
    "International Journal on Document Analysis and Recognition",
    "Pattern Analysis and Applications",
    "Machine Vision and Applications",
    "Signal Processing",
    "Image and Vision Computing",
    "Journal of Visual Communication and Image Representation",
    "Multimedia Tools and Applications",
    "Multimedia Systems",
    "Displays",
    "The Visual Computer",
    "Visual Computing",
    "IET Image Processing",
    "IET Computer Vision",
    "Pattern Recognition Letters",
    "Computational Visual Media",
    "Signal, Image and Video Processing",
    "Visual Informatics",
    "Journal of Electronic Imaging",
    "International Journal of Intelligent Systems",
    "Applied Intelligence",
    "Knowledge and Information Systems",
    "International Journal of Machine Learning and Cybernetics",
    "IEEE Transactions on Computational Social Systems",
    "ACM Transactions on Asian and Low-Resource Language Information Processing",
    "IEEE Transactions on Games",
    "Autonomous Agents and Multi-Agent Systems",
    "Argument & Computation",
    "Annals of Mathematics and Artificial Intelligence",
    "Artificial Intelligence and Law",
    "Journal of Experimental & Theoretical Artificial Intelligence",
    "Frontiers of Computer Science",
    "Frontiers of Information Technology & Electronic Engineering",
    "Computational Intelligence",
    "Connection Science",
    "Natural Computing",
    "Journal of Heuristics",
    "Evolutionary Computation",
    "Genetic Programming and Evolvable Machines",
    "Swarm Intelligence",
    "IEEE Computational Intelligence Magazine",
    "Soft Computing",
    "Memetic Computing",
    "Complex & Intelligent Systems",
    "International Journal of Fuzzy Systems",
    "Journal of Intelligent and Fuzzy Systems",
    "Evolving Systems",
    "International Journal of Bio-Inspired Computation",
    "International Journal of Computational Intelligence Systems",
    "Journal of Web Semantics",
    "Data & Knowledge Engineering",
    "Data Intelligence",
    "Big Data Research",
    "International Journal of Data Science and Analytics",
    "Knowledge Engineering Review",
    "Journal of Data and Information Quality",
    "International Journal of Web and Grid Services",
    "International Journal of Web Services Research",
    "International Journal of Semantic Computing",
    "International Journal on Semantic Web and Information Systems",
    "Journal of Information Security and Applications",
    "Computers & Security",
    "Security and Communication Networks",
    "Information Security Journal: A Global Perspective",
    "International Journal of Information Security",
    "International Journal of Network Management",
    "Wireless Networks",
    "Computer Communications",
    "Ad Hoc Networks",
    "Pervasive and Mobile Computing",
    "Journal of Network and Computer Applications",
    "Peer-to-Peer Networking and Applications",
    "Mobile Networks and Applications",
    "Journal of Communications and Networks",
    "Telecommunication Systems",
    "Annals of Telecommunications",
    "Photonic Network Communications",
    "International Journal of Communication Systems",
    "International Journal of Sensor Networks",
    "International Journal of Distributed Sensor Networks",
    "Journal of Cloud Computing",
    "Cluster Computing",
    "Journal of Grid Computing",
    "Journal of Parallel and Distributed Computing",
    "Concurrency and Computation: Practice and Experience",
    "Parallel Computing",
    "International Journal of High Performance Computing Applications",
    "Journal of Supercomputing",
    "Sustainable Computing: Informatics and Systems",
    "IEICE Transactions on Information and Systems",
    "IET Software",
    "Software Quality Journal",
    "International Journal on Software Tools for Technology Transfer",
    "Innovations in Systems and Software Engineering",
    "Journal of Software: Evolution and Process",
    "IEEE Software",
    "IT Professional",
    "IEEE Transactions on Professional Communication",
    "Journal of Computer Languages",
    "Journal of Logical and Algebraic Methods in Programming",
    "Formal Methods in System Design",
    "Higher-Order and Symbolic Computation",
    "Journal of Logic and Computation",
    "Logic Journal of the IGPL",
    "Mathematical Structures in Computer Science",
    "Theoretical Computer Science",
    "Information and Computation",
    "Theory of Computing Systems",
    "Discrete Event Dynamic Systems",
    "Journal of Combinatorial Optimization",
    "Algorithmica",
    "Computational Geometry",
    "Journal of Computational Biology",
    "IEEE/ACM Transactions on Computational Biology and Bioinformatics",
    "Journal of Computer Science and Technology",
    "Computing and Informatics",
    "Fundamenta Informaticae",
    "Computer Journal",
    "Journal of Computer and System Sciences",
    "Interdisciplinary Sciences: Computational Life Sciences",
    "Data Technologies and Applications",
    "International Journal of Information Technology and Decision Making",
    "Enterprise Information Systems",
    "Journal of Database Management",
    "Journal of Organizational and End User Computing",
    "International Journal of e-Collaboration",
    "Journal of Information Systems Education",
    "International Journal of Information Management",
    "Information Systems Frontiers",
    "Information Processing and Management",
    "Journal of Information Science",
    "Online Information Review",
    "Information Research",
    "Scientometrics",
    "Journal of Informetrics",
    "Library Hi Tech",
    "Journal of the Association for Information Science and Technology",
    "Aslib Journal of Information Management",
    "Data Analysis and Knowledge Discovery",
    "The Electronic Library",
    "Digital Library Perspectives",
    "Library & Information Science Research",
    "College & Research Libraries",
    "Information Technology and Libraries",
    "Reference Services Review",
    "Information Technology and People",
    "European Journal of Information Systems",
    "Journal of Strategic Information Systems",
    "Information and Organization",
    "Information Systems Journal",
    "Information Systems Research",
    "MIS Quarterly",
    "Journal of Management Information Systems",
    "ACM Transactions on Management Information Systems",
    "Journal of the American Medical Informatics Association",
    "International Journal of Medical Informatics",
    "Journal of Medical Internet Research",
    "BMC Medical Informatics and Decision Making",
    "Health Information Science and Systems",
    "IEEE Journal of Biomedical and Health Informatics",
    "Methods of Information in Medicine",
    "Journal of Biomedical Informatics",
    "Artificial Intelligence in Medicine",
    "Computer Methods and Programs in Biomedicine",
    "IEEE Transactions on Information Technology in Biomedicine",
    "Informatics for Health and Social Care",
    "Applied Clinical Informatics",
    "Computational and Mathematical Methods in Medicine",
    "Journal of Medical Systems",
    "BMC Bioinformatics",
    "Bioinformatics",
    "PLOS Computational Biology",
    "Briefings in Bioinformatics",
    "IEEE Transactions on NanoBioscience",
    "Computers in Biology and Medicine",
    "Database: The Journal of Biological Databases and Curation",
    "Journal of Integrative Bioinformatics",
    "Algorithms for Molecular Biology",
    "Journal of Computational Neuroscience",
    "Neuroinformatics",
    "Computers and Electronics in Agriculture",
    "Computers & Geosciences",
    "Computers & Industrial Engineering",
    "Computers & Operations Research",
    "Computers & Structures",
    "Engineering Applications of Artificial Intelligence",
    "Expert Systems with Applications",
    "Advanced Engineering Informatics",
    "Journal of Manufacturing Systems",
    "Robotics and Computer-Integrated Manufacturing",
    "Computer-Aided Design",
    "Computer-Aided Civil and Infrastructure Engineering",
    "IEEE Transactions on Intelligent Transportation Systems",
    "IEEE Transactions on Vehicular Technology",
    "IEEE Transactions on Industrial Informatics",
    "IEEE Transactions on Industrial Electronics",
    "IEEE Transactions on Automation Science and Engineering",
    "IEEE Transactions on Control Systems Technology",
    "IEEE Transactions on Systems, Man, and Cybernetics: Systems",
    "IEEE Transactions on Human-Machine Systems",
    "IEEE Transactions on Computational Intelligence and AI in Games",
    "IEEE Transactions on Affective Computing",
    "IEEE Transactions on Learning Technologies",
    "IEEE Transactions on Sustainable Computing",
    "IEEE Transactions on Green Communications and Networking",
    "IEEE Transactions on Network and Service Management",
    "IEEE Transactions on Cognitive Communications and Networking",
    "IEEE Transactions on Molecular, Biological and Multi-Scale Communications",
    "IEEE Transactions on Signal and Information Processing over Networks",
    "IEEE Transactions on Technology and Society",
    "IEEE Transactions on Artificial Intelligence",
    "IEEE Open Journal of the Computer Society",
    "IEEE Open Journal of the Communications Society",
    "IEEE Open Journal of Engineering in Medicine and Biology",
    "IEEE Open Journal of the Industrial Electronics Society",
    "IEEE Open Journal of Power Electronics",
    "IEEE Open Journal of Signal Processing",
    "IEEE Open Journal of Vehicular Technology",
    "IEEE Open Journal of Intelligent Transportation Systems",
    "IEEE Open Journal of Antennas and Propagation",
    "IEEE Open Journal of Circuits and Systems",
    "IEEE Open Journal of Nanotechnology",
    "IEEE Open Journal of the Solid-State Circuits Society",
    "ACM Journal on Emerging Technologies in Computing Systems",
    "ACM Transactions on Autonomous and Adaptive Systems",
    "ACM Transactions on Accessible Computing",
    "ACM Transactions on Applied Perception",
    "ACM Transactions on Architecture and Code Optimization",
    "ACM Transactions on Asian and Low-Resource Language Information Processing",
    "ACM Transactions on Computational Logic",
    "ACM Transactions on Computation Theory",
    "ACM Transactions on Computer-Human Interaction",
    "ACM Transactions on Computing Education",
    "ACM Transactions on Cyber-Physical Systems",
    "ACM Transactions on Design Automation of Electronic Systems",
    "ACM Transactions on Economics and Computation",
    "ACM Transactions on Embedded Computing Systems",
    "ACM Transactions on Interactive Intelligent Systems",
    "ACM Transactions on Internet Technology",
    "ACM Transactions on Management Information Systems",
    "ACM Transactions on Mathematical Software",
    "ACM Transactions on Modeling and Computer Simulation",
    "ACM Transactions on Multimedia Computing, Communications, and Applications",
    "ACM Transactions on Privacy and Security",
    "ACM Transactions on Reconfigurable Technology and Systems",
    "ACM Transactions on Spatial Algorithms and Systems",
    "ACM Transactions on Speech and Language Processing",
    "ACM Transactions on Storage",
    "ACM Transactions on the Web",
    "ACM Transactions on Computing for Healthcare",
    "ACM Transactions on Evolutionary Learning and Optimization",
    "ACM Transactions on Recommender Systems",
    "ACM Transactions on Quantum Computing",
    "ACM Transactions on Social Computing",
    "Proceedings of the ACM on Programming Languages",
    "Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies",
    "Proceedings of the ACM on Measurement and Analysis of Computing Systems",
    "Proceedings of the ACM on Human-Computer Interaction",
    "Proceedings of the ACM on Computer Graphics and Interactive Techniques",
    "Proceedings of the ACM on Networking",
    "Proceedings of the ACM on Software Engineering",
    "Digital Threats: Research and Practice",
    "ACM SIGAPP Applied Computing Review",
    "ACM SIGBED Review",
    "ACM SIGBioinformatics Record",
    "ACM SIGCAS Computers and Society",
    "ACM SIGCOMM Computer Communication Review",
    "ACM SIGCSE Bulletin",
    "ACM SIGDA Newsletter",
    "ACM SIGecom Exchanges",
    "ACM SIGEVOlution",
    "ACM SIGGRAPH Computer Graphics",
    "ACM SIGIR Forum",
    "ACM SIGITE Newsletter",
    "ACM SIGKDD Explorations Newsletter",
    "ACM SIGMETRICS Performance Evaluation Review",
    "ACM SIGMICRO Newsletter",
    "ACM SIGMIS Database",
    "ACM SIGMOBILE Mobile Computing and Communications Review",
    "ACM SIGMOD Record",
    "ACM SIGMultimedia Records",
    "ACM SIGOPS Operating Systems Review",
    "ACM SIGPLAN Notices",
    "ACM SIGSAC Review",
    "ACM SIGSAM Bulletin",
    "ACM SIGSIM Simulation Digest",
    "ACM SIGSOFT Software Engineering Notes",
    "ACM SIGUCCS Newsletter",
    "ACM SIGWEB Newsletter",
    "Communications of the ACM",
    "Journal of the ACM",
    "ACM Computing Surveys",
]


# ============================================================
# 学术等级判定函数
# ============================================================

def classify_academic_level(venue: str, source_type: str = "") -> dict:
    """
    根据会议/期刊名称判定学术等级
    返回 {"level": str, "label": str, "venue_type": str}
    """
    if not venue:
        if source_type == "preprint":
            return {"level": "preprint", "label": "arXiv预印本", "venue_type": "preprint"}
        return {"level": "unknown", "label": "未分类", "venue_type": "unknown"}

    venue_lower = venue.lower().strip()

    # 顶级期刊
    for j in TOP_JOURNALS:
        if j.lower() in venue_lower:
            return {"level": "top_journal", "label": "顶级期刊", "venue_type": "journal"}

    # CCF A 期刊
    for j in CCF_A_JOURNALS:
        if j.lower() in venue_lower:
            return {"level": "ccf_a", "label": "CCF A类期刊", "venue_type": "journal"}

    # CCF B 期刊
    for j in CCF_B_JOURNALS:
        if j.lower() in venue_lower:
            return {"level": "ccf_b", "label": "CCF B类期刊", "venue_type": "journal"}

    # CCF C 期刊
    for j in CCF_C_JOURNALS:
        if j.lower() in venue_lower:
            return {"level": "ccf_c", "label": "CCF C类期刊", "venue_type": "journal"}

    # CCF A 会议
    for c in CCF_A_CONFERENCES:
        if c.lower() in venue_lower:
            return {"level": "ccf_a", "label": "CCF A类会议", "venue_type": "conference"}

    # CCF B 会议
    for c in CCF_B_CONFERENCES:
        if c.lower() in venue_lower:
            return {"level": "ccf_b", "label": "CCF B类会议", "venue_type": "conference"}

    # CCF C 会议
    for c in CCF_C_CONFERENCES:
        if c.lower() in venue_lower:
            return {"level": "ccf_c", "label": "CCF C类会议", "venue_type": "conference"}

    # 顶级会议 (不在CCF列表但公认顶级)
    top_conferences_extra = ["neurips", "icml", "iclr", "acl", "emnlp", "aaai", "ijcai",
                             "cvpr", "iccv", "eccv", "sigir", "www", "kdd", "sigmod",
                             "vldb", "icde", "stoc", "focs", "soda", "sosp", "osdi"]
    for c in top_conferences_extra:
        if c in venue_lower:
            return {"level": "top_conference", "label": "顶级会议", "venue_type": "conference"}

    # 根据来源类型判断
    if source_type == "preprint":
        return {"level": "preprint", "label": "arXiv预印本", "venue_type": "preprint"}
    elif source_type == "journal":
        return {"level": "other_journal", "label": "其他期刊", "venue_type": "journal"}
    elif source_type == "conference":
        return {"level": "other_conference", "label": "其他会议", "venue_type": "conference"}

    return {"level": "unknown", "label": "未分类", "venue_type": "unknown"}


def is_high_level(level: str) -> bool:
    """判断是否为高水平论文"""
    return level in ("top_conference", "top_journal", "ccf_a", "ccf_b")


# ============================================================
# 会议/期刊快速筛选列表
# ============================================================

VENUE_FILTER_OPTIONS = [
    "ACL", "EMNLP", "NAACL", "COLING", "EACL", "AACL",
    "NeurIPS", "ICML", "ICLR", "AAAI", "IJCAI", "UAI", "AISTATS",
    "SIGIR", "CIKM", "WSDM", "WWW", "KDD", "TheWebConf",
    "CVPR", "ICCV", "ECCV",
    "ICLR", "CoNLL", "TACL", "CL", "JMLR", "T-PAMI", "TKDE",
    "NAACL-HLT", "ACL-IJCNLP", "EMNLP-IJCNLP",
    "Findings of ACL", "Findings of EMNLP", "Findings of NAACL",
    "ICRA", "IROS", "RSS", "CoRL",
    "SIGMOD", "VLDB", "ICDE", "PODS",
    "SIGCOMM", "NSDI", "MobiCom", "INFOCOM",
    "CCS", "S&P", "USENIX Security", "NDSS",
    "ISCA", "MICRO", "HPCA", "ASPLOS",
    "PLDI", "POPL", "OOPSLA", "ICFP",
    "SOSP", "OSDI", "EuroSys", "USENIX ATC",
    "CHI", "UIST", "CSCW", "Ubicomp",
    "ICSE", "FSE", "ASE", "ISSTA",
    "DAC", "ICCAD", "DATE",
]