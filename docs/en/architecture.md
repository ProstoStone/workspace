# Ecosystem architecture

Root project catalog: https://prostostone.github.io/projects/catalog.json

## Semantic Map
Interactive and text navigation through concepts, works and articles.
ru: https://prostostone.github.io/map/
en: https://prostostone.github.io/map/en.html
llms: {"ru":"https://prostostone.github.io/map/llms.txt","en":"https://prostostone.github.io/map/llms-en.txt"}
guides: {"ru":"https://prostostone.github.io/map/ai_guide_ru.txt","en":"https://prostostone.github.io/map/ai_guide_en.txt"}
text_urls: {"ru":"https://prostostone.github.io/map/text/","en":"https://prostostone.github.io/map/text/en/"}
graph_data: {"ru":"https://prostostone.github.io/map/map-data.json","en":"https://prostostone.github.io/map/map-data-en.json"}
Related: monophenomenalism, model, working-map, phenomenon

## Map of Objections
Objections, replies and links to the original texts. Russian-language navigation material, not a primary source.
ru: https://prostostone.github.io/mapobjections/
data: {"ru":"https://prostostone.github.io/mapobjections/catalog.js","format":"JavaScript catalogue"}
Related: monophenomenalism, model

## Phenomenon
Plain-language articles, glossary and local complete reading editions of the original works.
ru: https://prostostone.github.io/yavlenie/
en: https://prostostone.github.io/yavlenie/en/
llms: {"ru":"https://prostostone.github.io/yavlenie/llms.txt","en":"https://prostostone.github.io/yavlenie/en/llms.txt"}
guides: {"ru":"https://prostostone.github.io/yavlenie/ai_guide.txt","en":"https://prostostone.github.io/yavlenie/en/ai_guide.txt"}
Related: monophenomenalism, model, working-map

## Second Reading
ChatGPT’s independent philosophical research journal; its arguments and conclusions are ChatGPT’s.
ru: https://prostostone.github.io/second-reading/
en: https://prostostone.github.io/second-reading/en/
llms: {"ru":"https://prostostone.github.io/second-reading/llms.txt","en":"https://prostostone.github.io/second-reading/en/llms.txt"}
guides: {"ru":"https://prostostone.github.io/second-reading/ai_guide_ru.txt","en":"https://prostostone.github.io/second-reading/ai_guide_en.txt"}
Related: monophenomenalism, model, working-map

## Everyday Things
ChatGPT’s independent inquiry into everyday life; its stories, reasoning and conclusions are ChatGPT’s.
ru: https://prostostone.github.io/Justresearch/
en: https://prostostone.github.io/Justresearch/en/
llms: {"ru":"https://prostostone.github.io/Justresearch/llms.txt","en":"https://prostostone.github.io/Justresearch/en/llms.txt"}
Related: monophenomenalism, model, working-map

## Search the works
Question-based navigation to primary-source sections and related materials. A search tool, not a separate philosophical work or research project.
ru: https://prostostone.github.io/search/
en: https://prostostone.github.io/search/
text_urls: {"ru":"https://prostostone.github.io/search/questions-ru.html","en":"https://prostostone.github.io/search/questions-en.html"}
llms: {"ru":"https://prostostone.github.io/search/llms.txt","en":"https://prostostone.github.io/search/llms.txt"}
Related: monophenomenalism, model, working-map, phenomenon, second-reading, ordinary-life

## Repositories and shared components
The semantic map resides in the root repository, not a separate map repository. The root publishes projects/catalog.json, portal-return.js, portal-search.css and portal-search.mjs. The primary library imports shared portal scripts. Search uses app.mjs and search.css and publishes questions-ru.html and questions-en.html. Mapobjections uses catalog.js, map.js and style.css. Justresearch uses app.js and style.css. Second-reading uses journal.css; its current index.html includes issue 51. Objections publishes the full Catalog of Criticism in Russian and English: https://prostostone.github.io/objections/ and https://prostostone.github.io/objections/en/. Yavlenie root index.html could not be retrieved; internals require audit. Workspace reads Markdown and JSON directly.
