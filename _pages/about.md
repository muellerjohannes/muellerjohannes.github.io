---
permalink: /
excerpt: "About me"
author_profile: true
redirect_from: 
  - /about/
  - /about.html
---

I am a postdoc in the [Stochastic Analysis in the Sciences](https://rg-sais.de/) group at TU Berlin.

I study how the geometry of a learning problem can guide the design and analysis of optimization algorithms. I work on [natural gradient methods](https://proceedings.mlr.press/v202/muller23b.html) for solving PDEs with neural networks and on the convergence of [policy gradient methods](https://doi.org/10.1007/s41884-023-00106-z) in reinforcement learning.

In my recent work on flow-based generative models, I study how perturbations of a velocity field affect the probability measures it transports. Benjamin Gess and I introduced the [advective Fisher–Rao metric](https://arxiv.org/abs/2608.12111) to quantify this effect.

{% comment %}Keep the full Markdown list for both update scripts. Render only the first five bullets.{% endcomment %}
{% capture news_source %}
## News

* On January 12th, I will give the talk [*The Advective Fisher-Rao Geometry of Deterministic Measure Transport*](https://www.imperial.ac.uk/mathematical-finance/events/finance-and-stochastics/) at Finance and Stochastics seminars, Imperial College. <!-- news:talk:2027-01-12:12242f74 -->
* On December 21st, I gave the talk [*In which geometry should I train my flow-based generative model?*](https://www.syscop.de/event/workshop-structured-learning-geometry-optimization) at Workshop on Structured Learning: Geometry in Optimization, University of Freiburg. <!-- news:talk:2026-12-21:f4586c0f -->
* On December 10th, I gave the talk [*The Advective Fisher-Rao Geometry of Deterministic Measure Transport*](https://wias-berlin.de/workshops/YRM2026/) at 23rd Annual Berlin-Oxford Young Researchers Meeting on Applied Stochastic Analysis. <!-- news:talk:2026-12-10:12242f74 -->
* On November 18th, I gave the talk [*Geometry-Aware Preconditioning in Scientific Machine Learning*](https://meetings.siam.org/sess/dsp_programsess.cfm?SESSIONCODE=89619) at Minisymposium Model-Based Geometry-Aware Preconditioning for Scientific Machine Learning, SIAM Conference on Mathematics of Data Science. <!-- news:talk:2026-11-18:b3e26485 -->
* On October 2nd, I will give the talk [*The Advective Fisher-Rao Geometry of Deterministic Measure Transport*](https://www.mis.mpg.de/events/event/the-advective-fisher-rao-geometry-of-deterministic-measure-transport) at AG Analysis-Probability, MPI MiS.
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
