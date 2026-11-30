"""Invented demo corpus: used by `seed_documents` and by the evaluation harness (eval/).

All titles, abstracts and texts are fictitious. Each entry has a stable `key` used in
eval/corpus.csv and eval/qrels.csv.
"""

from .demo_pdfs import LOREM_EN, LOREM_FR, Paper

# key, type, visibility, axe index (seed AXES order), language, title, authors, keywords,
# abstract (in the document language), topic paragraph repeated in the body.
CORPUS = [
    ("iot-crypto", "ARTICLE", "PUBLIC", 0, "en",
     "Lightweight Chaotic Image Encryption for IoT Devices",
     ["Amira Bensalah", "Karim Trabelsi"], ["image encryption", "IoT", "chaotic maps"],
     ("We propose a lightweight image encryption scheme based on chaotic logistic maps for "
     "constrained Internet of Things devices, with low memory and energy usage."),
     ("The cipher permutes pixels with a logistic map and diffuses them with an XOR keystream. "
     "Security analysis covers key sensitivity, histogram uniformity and correlation of "
     "adjacent pixels on low-power microcontrollers.")),
    ("glioma", "ARTICLE", "PUBLIC", 1, "en",
     "Glioma Segmentation in Brain MRI with a 3D U-Net",
     ["Sana Mejri", "Youssef Gharbi"], ["glioma", "MRI", "U-Net", "segmentation"],
     ("We segment brain tumours (gliomas) in multimodal MRI volumes with a 3D U-Net trained "
     "with a Dice loss, and report results on a public brain tumour benchmark."),
     ("The convolutional neural network (CNN) encoder-decoder uses skip connections. Tumour "
     "sub-regions such as oedema and enhancing core are delineated voxel by voxel.")),
    ("gnn-med", "ARTICLE", "PUBLIC", 3, "en",
     "Graph Neural Networks for Medication Recommendation",
     ["Nour Hamdi", "Amira Bensalah"], ["graph neural network", "recommendation", "drugs"],
     ("We recommend safe drug combinations from electronic health records with a graph neural "
     "network that models drug-drug interactions."),
     ("Patients visits are encoded as graphs; the GNN predicts a medication set while "
     "penalising adverse drug interactions. Recommender systems for prescriptions are compared.")),
    ("xai-mammo", "ARTICLE", "PUBLIC_RESUME", 3, "en",
     "Explainable Deep Learning for Breast Cancer Screening in Mammography",
     ["Ines Ayari", "Sana Mejri"], ["explainable AI", "mammography", "breast cancer"],
     ("We study explainable artificial intelligence for mammogram classification and compare "
     "saliency maps such as Grad-CAM with radiologist annotations."),
     ("Interpretability matters for clinicians: heatmaps highlight suspicious masses and "
     "microcalcifications in breast tissue.")),
    ("watermark", "ARTICLE", "PUBLIC", 0, "en",
     "Robust Video Watermarking with Swin Transformers",
     ["Karim Trabelsi", "Mehdi Jaziri"], ["watermarking", "video", "transformer"],
     ("We embed invisible watermarks in video frames with a Swin Transformer and evaluate "
     "robustness against compression, cropping and re-encoding attacks."),
     ("Copyright protection of digital video requires imperceptible marks; the attention-based "
     "embedder survives H.264 compression.")),
    ("embryo", "ARTICLE", "INTERNE", 1, "en",
     "Human Embryo Image Segmentation for In Vitro Fertilisation",
     ["Sana Mejri", "Leila Chaabane"], ["embryo", "segmentation", "IVF"],
     ("We segment blastocyst components in time-lapse microscopy images to assist embryologists "
     "in in vitro fertilisation clinics."),
     "Inner cell mass and trophectoderm are delineated; the model assists embryo grading."),
    ("ecg-stress", "ARTICLE", "PUBLIC", 1, "en",
     "Stress Detection from ECG Signals with Recurrent Networks",
     ["Youssef Gharbi", "Nour Hamdi"], ["ECG", "stress detection", "LSTM"],
     ("We detect mental stress from electrocardiogram signals recorded by wearable sensors "
     "using heart rate variability features and an LSTM network."),
     ("Heart rate variability, wearable devices and physiological signals feed a recurrent "
     "neural network that classifies stress episodes.")),
    ("cloud-alloc", "ARTICLE", "PUBLIC", 0, "fr",
     "Allocation dynamique des ressources dans le cloud par métaheuristiques",
     ["Mehdi Jaziri", "Amira Bensalah"], ["cloud computing", "allocation de ressources",
                                          "métaheuristiques"],
     ("Nous proposons une allocation dynamique des machines virtuelles dans le cloud fondée "
     "sur un algorithme génétique et une recherche tabou, afin de réduire la consommation "
     "d'énergie des centres de données."),
     ("L'ordonnancement des tâches et le placement des machines virtuelles sont formulés comme "
     "un problème d'optimisation combinatoire multi-objectif.")),
    ("summarization", "ARTICLE", "PUBLIC", 2, "en",
     "Hybrid Text Summarization with BART and Extractive Ranking",
     ["Leila Chaabane", "Ines Ayari"], ["text summarization", "BART", "NLP"],
     ("We combine extractive sentence ranking with an abstractive BART model to summarise long "
     "scientific articles."),
     ("Natural language processing pipelines rank sentences with TextRank before a sequence-to-"
     "sequence transformer rewrites the summary; ROUGE scores are reported.")),
    ("gaussian", "ARTICLE", "PUBLIC", 1, "en",
     "3D Gaussian Splatting on Limited Hardware",
     ["Mehdi Jaziri", "Youssef Gharbi"], ["3D reconstruction", "Gaussian splatting",
                                          "rendering"],
     ("We make 3D Gaussian splatting usable on consumer GPUs with limited memory by pruning "
     "and quantising Gaussians."),
     "Novel view synthesis and real-time rendering of scenes reconstructed from photographs."),
    ("arabic-asr", "ARTICLE", "PUBLIC", 1, "fr",
     "Reconnaissance automatique de la parole arabe dialectale",
     ["Leila Chaabane", "Karim Trabelsi"], ["reconnaissance de la parole", "arabe",
                                            "dialecte tunisien"],
     ("Nous présentons un système de reconnaissance automatique de la parole pour l'arabe "
     "dialectal tunisien, entraîné sur un corpus oral annoté."),
     ("Le modèle acoustique et le modèle de langue sont adaptés au dialecte ; le taux d'erreur "
     "sur les mots (WER) est mesuré sur des enregistrements spontanés.")),
    ("ontology", "ARTICLE", "PUBLIC", 2, "fr",
     "Indexation multimédia fondée sur une ontologie de domaine",
     ["Ines Ayari", "Nour Hamdi"], ["ontologie", "indexation multimédia", "web sémantique"],
     ("Nous proposons une indexation sémantique de documents multimédias fondée sur une "
     "ontologie de domaine et des annotations RDF."),
     ("La recherche d'information exploite les concepts de l'ontologie et les requêtes SPARQL "
     "pour retrouver images et vidéos annotées.")),
    ("vrp", "ARTICLE", "PUBLIC", 0, "en",
     "A Hybrid Metaheuristic for the Vehicle Routing Problem with Time Windows",
     ["Mehdi Jaziri", "Karim Trabelsi"], ["vehicle routing", "metaheuristics",
                                          "time windows"],
     ("We solve the vehicle routing problem with time windows with a hybrid of ant colony "
     "optimisation and local search."),
     ("Logistics delivery tours minimise travelled distance under capacity and time-window "
     "constraints; operations research benchmarks are used.")),
    ("federated", "ARTICLE", "PUBLIC", 3, "en",
     "Federated Learning for Privacy-Preserving Healthcare Analytics",
     ["Nour Hamdi", "Ines Ayari"], ["federated learning", "privacy", "healthcare"],
     ("We train models across hospitals with federated learning so that patient data never "
     "leaves each institution."),
     ("Differential privacy and secure aggregation protect medical records while the global "
     "model converges.")),
    ("these-xai", "THESE", "PRIVE", 3, "fr",
     "Apprentissage profond explicable pour l'aide au diagnostic médical",
     ["Ines Ayari"], ["apprentissage profond", "explicabilité", "diagnostic médical"],
     ("Cette thèse étudie l'explicabilité des réseaux de neurones profonds appliqués à l'aide "
     "au diagnostic médical à partir d'images."),
     ("Les cartes de saillance et les explications contrefactuelles sont évaluées avec des "
     "médecins radiologues.")),
]


def demo_doi(key: str) -> str:
    """Opaque DOI so the corpus key never leaks into the indexed text."""
    return f"10.5555/limtic.d{[e[0] for e in CORPUS].index(key):02d}"


def paper_for(entry, annee=2024) -> Paper:
    key, _type, _vis, _axe, lang, titre, auteurs, keywords, abstract, topic = entry
    filler = LOREM_FR if lang == "fr" else LOREM_EN
    body = (topic + " ") * 3 + filler * 4
    return Paper(
        titre=titre, auteurs=auteurs, keywords=keywords,
        abstract=abstract if lang == "en" else "",
        resume=abstract if lang == "fr" else "",
        sections=[("Introduction", body), ("Méthode" if lang == "fr" else "Method", body),
                  ("Conclusion", topic + " " + filler)],
        references=["J. Doe. A fictitious reference. 2019.", "R. Roe. Another one. 2021."],
        doi=demo_doi(key),
        annee=annee,
    )
