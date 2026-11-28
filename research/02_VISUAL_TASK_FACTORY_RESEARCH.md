# 02 — Visual Task Factory Deep Research

*Prepared on 2026-11-27*

---

## 1. Executive Summary

This report analyzes the current landscape of synthetic visual task generation and chart reasoning benchmarks. The field is rapidly shifting from static human-annotated datasets toward programmatic, code-driven generation pipelines that guarantee deterministic ground truth by coupling visual rendering (e.g., Matplotlib, Blender, D3.js) with structured data and logical question generation.

---

## 2. Key Benchmarks and Datasets

| Dataset | Focus | Generation Type | Key Characteristics |
| :--- | :--- | :--- | :--- |
| **ChartQA** | Chart Reasoning | Hybrid (Human + Machine) | Real-world charts, open-vocabulary QA, requires visual+logical reasoning. |
| **FigureQA** | Scientific Charts | Synthetic | Relational templates (15 types), unlimited samples, relational reasoning. |
| **DVQA** | Bar Charts | Synthetic | Control over templates/noise, focus on bar chart structural understanding. |
| **PlotQA** | Scientific Plots | Synthetic/Hybrid | Large-scale, addresses limitations of earlier synthetic datasets (variability, real-valued data). |
| **ChartX** | Diverse Charts | Hybrid/Benchmarking | Multi-modal, 18 chart types, code-grounded QA. |
| **CLEVR** | Spatial/Compositional | Synthetic (3D) | Diagnostic, compositional language, minimal bias. |
| **GQA** | Real-world Reasoning | Scene Graphs | Compositional, multi-step, real-world images. |
| **NLVR2** | Natural Language Reasoning | Real Photographs | Compositional, true/false task on image pairs. |
| **DocVQA/InfoVQA** | Documents/Infographics | Real-world | Layout/text extraction + reasoning, extractive QA. |
| **ChartM3** | Multi-dimensional Charts | Code-driven pipeline | Multi-stage pipeline constructing complex multi-dimensional and multi-step reasoning data. |

---

## 3. Technical Approaches to Deterministic Ground Truth

The most robust pipelines in this field achieve ground truth by ensuring that the **visual output (image)** and the **ground truth (answer/data)** originate from the same deterministic data structure.

### Rendering Engines and Code-Driven Pipelines
- **Matplotlib/D3.js**: Standard for chart generation. By controlling the data structures passed to these libraries, the system knows the exact bar heights, positions, and labels rendered, eliminating ambiguity in the ground truth.
- **Blender/Kubric**: Used for 3D visual reasoning benchmarks (e.g., CLEVR). These engines allow precise control over scene composition, object attributes, and spatial relationships.
- **ChartM3**: A recent example of a multi-stage code-driven pipeline for constructing complex multi-dimensional and multi-step reasoning data.

### Key Advantages of Synthetic Data
1. **Determinism:** Because the image generation is governed by code, the underlying data used to create the image is the canonical truth.
2. **Control:** Allows for precise manipulation of variables (e.g., changing bar heights, noise, color schemes) to test model robustness.
3. **Scalability:** Enables the generation of millions of diverse samples without human annotation costs.

---

## 4. Gap Analysis and Unsolved Problems

Despite advances, several challenges remain for visual task generation:

- **Generalization Gap:** Systems trained on synthetic data (e.g., ChartOCR) often struggle to generalize to diverse, real-world visual styles and layouts.
- **Realism vs. Control:** Maintaining visual realism while ensuring programmatic control over every element remains a significant tradeoff.
- **Complex Reasoning:** Many synthetic datasets focus on elementary visual reasoning. Generating highly complex, domain-specific multi-step reasoning tasks that scale to foundation model capabilities is still nascent.
- **Unified Evaluation:** Lack of a singular benchmark that covers diverse scenarios, languages, and formats effectively is partially addressed by newer projects like ChartArena, but standardization remains an issue.

---

## 5. Sources and References

1. **ChartQA**: [ACL Anthology](https://aclanthology.org/2022.findings-acl.177/), [GitHub](https://github.com/vis-nlp/chartqa)
2. **FigureQA**: [Microsoft Research](https://www.microsoft.com/en-us/research/project/figureqa-dataset/), [OpenReview](https://openreview.net/forum?id=SyunbfbAb)
3. **DVQA**: [GitHub](https://github.com/kushalkafle/DVQA_dataset), [CVPR 2018 Paper](https://openaccess.thecvf.com/content_cvpr_2018/papers/Kafle_DVQA_Understanding_Data_CVPR_2018_paper.pdf)
4. **PlotQA**: [GitHub](https://github.com/iitmnlp/PlotQA), [WACV 2020 Paper](https://openaccess.thecvf.com/content_WACV_2020/html/Methani_PlotQA_Reasoning_over_Scientific_Plots_WACV_2020_paper.html)
5. **UniChart**: [ACL Anthology](https://aclanthology.org/2023.emnlp-main.906), [GitHub](https://github.com/vis-nlp/UniChart)
6. **CLEVR**: [Stanford](https://cs.stanford.edu/people/jcjohns/clevr/), [GitHub](https://github.com/facebookresearch/clevr-dataset-gen)
7. **NLVR2**: [Cornell](https://lil.nlp.cornell.edu/nlvr), [Hugging Face](https://huggingface.co/datasets/lmms-lab/NLVR2)
8. **GQA**: [Stanford](https://cs.stanford.edu/people/dorarad/gqa), [CVPR 2019 Paper](https://openaccess.thecvf.com/content_CVPR_2019/papers/Hudson_GQA_A_New_Dataset_for_Real-World_Visual_Reasoning_and_Compositional_CVPR_2019_paper.pdf)
9. **ChartX/ChartVLM**: [GitHub](https://github.com/InternScience/ChartVLM), [arXiv](https://arxiv.org/html/2402.12185v5)
10. **ChartM3 (Pipeline)**: [arXiv](https://arxiv.org/html/2511.02415)
11. **Kubric**: [CVPR 2022 Paper](https://openaccess.thecvf.com/content/CVPR2022/papers/Greff_Kubric_A_Scalable_Dataset_Generator_CVPR_2022_paper.pdf)
12. **InfoVQA**: [WACV 2022 Paper](https://openaccess.thecvf.com/content/WACV2022/papers/Mathew_InfographicVQA_WACV_2022_paper)