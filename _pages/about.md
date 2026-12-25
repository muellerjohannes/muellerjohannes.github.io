---
permalink: /
excerpt: "About me"
author_profile: true
redirect_from: 
  - /about/
  - /about.html
---

I am a postdoc in the [Stochastic Analysis in the Sciences](https://rg-sais.de/) group at TU Berlin.

{% include introduction.md %}

{% comment %}Keep the full Markdown list for both update scripts. Render only the first five bullets.{% endcomment %}
{% capture news_source %}
## News

* 12 Jan 2027: I will speak at Imperial College London’s [Finance and Stochastics Seminar](https://www.imperial.ac.uk/mathematical-finance/events/finance-and-stochastics/). <!-- news:talk:2027-01-12:12242f74 -->
* 21 Dec 2026: I spoke at the [Structured Learning workshop](https://www.syscop.de/event/workshop-structured-learning-geometry-optimization) at the University of Freiburg. <!-- news:talk:2026-12-21:f4586c0f -->
* 10 Dec 2026: I spoke at the [Berlin–Oxford Young Researchers Meeting on Applied Stochastic Analysis](https://wias-berlin.de/workshops/YRM2026/). <!-- news:talk:2026-12-10:12242f74 -->
* 18 Nov 2026: I spoke at the [SIAM Conference on Mathematics of Data Science](https://meetings.siam.org/sess/dsp_programsess.cfm?SESSIONCODE=89619) in Salt Lake City. <!-- news:talk:2026-11-18:b3e26485 -->
* 2 Oct 2026: I spoke at the [AG Analysis–Probability](https://www.mis.mpg.de/events/event/the-advective-fisher-rao-geometry-of-deterministic-measure-transport) at MPI MiS in Leipzig.
* On September 9, a new publication [*Curvature-Aware Optimization for High-Accuracy Physics-Informed Neural Networks*](https://doi.org/10.1016/j.cma.2026.119289) appeared in Computer Methods in Applied Mechanics and Engineering (2026).
* On August 13th, I gave the talk *The Advective Fisher-Rao Geometry on Deterministic Flows of Measures* at the [Institute for Data Science Foundations (TUHH)](https://www.tuhh.de/dsf/).
* From August 3rd-7th, together with Siddhartha Mishra and Marius Zeinhofer, I organized a Mini-Workshop on [**Geometric Methods in Scientific Machine Learning**](https://www.mfo.de/www/activity/2632b) at Mathematisches Forschungsinstitut Oberwolfach.
* From July 27th-31st, I participated in the retreat-style workshop [*Fluid Dynamics, Singularities, and AI-Driven Discovery*](https://speinshart.ai/pulse/e/fluid-dynamics-singularities-and-ai-driven-discovery/) at the Speinshart Scientific Center for AI and SuperTech.
* In June, together with Martin Holler, Erion Morina, and Konstantin Riedl, I organized a Mini-Workshop on [**Scientific Machine Learning**](https://meetings.siam.org/sess/dsp_programsess.cfm?SESSIONCODE=87674) at SIAM Conference on Optimization (OP26) in Edinburgh.
* On June 3rd, I gave a talk at the Minisymposium [Implicit Bias in Neural Network Optimization](https://meetings.siam.org/sess/dsp_programsess.cfm?SESSIONCODE=87736) at SIAM Conference on Optimization (OP26) in Edinburgh.
* On April 30th, I gave a talk at the [Workshop on Structured Learning: Constraints and Geometry in Reinforcement Learning and Scientific Machine Learning](https://www.syscop.de/event/workshop-structured-learning-constraints-and-geometry-reinforcement-learning-and-scientific) at the University of Freiburg.
{% endcapture %}
{% capture bullet %}
* {% endcapture %}
{% assign news = news_source | split: bullet %}
{{ news.first }}{% for item in news offset:1 limit:5 %}{{ bullet }}{{ item }}{% endfor %}
