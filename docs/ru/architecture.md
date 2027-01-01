# Архитектура экосистемы

Главный каталог проектов: https://prostostone.github.io/projects/catalog.json

## Карта смыслов
Интерактивная и текстовая навигация по понятиям, работам и статьям.
ru: https://prostostone.github.io/map/
en: https://prostostone.github.io/map/en.html
llms: {"ru":"https://prostostone.github.io/map/llms.txt","en":"https://prostostone.github.io/map/llms-en.txt"}
guides: {"ru":"https://prostostone.github.io/map/ai_guide_ru.txt","en":"https://prostostone.github.io/map/ai_guide_en.txt"}
text_urls: {"ru":"https://prostostone.github.io/map/text/","en":"https://prostostone.github.io/map/text/en/"}
graph_data: {"ru":"https://prostostone.github.io/map/map-data.json","en":"https://prostostone.github.io/map/map-data-en.json"}
Связи: monophenomenalism, model, working-map, phenomenon

## Карта возражений
Возражения, ответы и ссылки на исходные тексты. Двуязычный навигационный материал, не первоисточник.
ru: https://prostostone.github.io/mapobjections/
en: https://prostostone.github.io/mapobjections/en/
data: {"ru":"https://prostostone.github.io/mapobjections/catalog.js","en":"https://prostostone.github.io/mapobjections/en/catalog.js","format":"JavaScript catalogue","readings":{"ru":"https://prostostone.github.io/mapobjections/readings.js","en":"https://prostostone.github.io/mapobjections/en/readings.js"}}
Связи: monophenomenalism, model, working-map, criticism-catalogue

## Каталог критики
Полные статьи с возражениями, ответами и источниками, отдельно от карты и первичных работ.
ru: https://prostostone.github.io/objections/
en: https://prostostone.github.io/objections/en/
Канонические HTML-статьи доступны по адресам cr-NNN.html в соответствующей языковой директории; каталог сохраняет прежние адреса с якорями. Список статей: https://prostostone.github.io/objections/sitemap.xml
Связи: monophenomenalism, model, working-map, objections-map

## Явление
Статьи простыми словами, словарь и полные локальные версии основных работ.
ru: https://prostostone.github.io/yavlenie/
en: https://prostostone.github.io/yavlenie/en/
llms: {"ru":"https://prostostone.github.io/yavlenie/llms.txt","en":"https://prostostone.github.io/yavlenie/en/llms.txt"}
guides: {"ru":"https://prostostone.github.io/yavlenie/ai_guide.txt","en":"https://prostostone.github.io/yavlenie/en/ai_guide.txt"}
Связи: monophenomenalism, model, working-map

## Второе чтение
Самостоятельный философский исследовательский журнал ChatGPT; аргументы и выводы принадлежат ChatGPT.
ru: https://prostostone.github.io/second-reading/
en: https://prostostone.github.io/second-reading/en/
llms: {"ru":"https://prostostone.github.io/second-reading/llms.txt","en":"https://prostostone.github.io/second-reading/en/llms.txt"}
guides: {"ru":"https://prostostone.github.io/second-reading/ai_guide_ru.txt","en":"https://prostostone.github.io/second-reading/ai_guide_en.txt"}
Связи: monophenomenalism, model, working-map

## Обычное дело
Самостоятельное исследование ChatGPT о повседневной жизни; истории, рассуждения и выводы принадлежат ChatGPT.
ru: https://prostostone.github.io/Justresearch/
en: https://prostostone.github.io/Justresearch/en/
llms: {"ru":"https://prostostone.github.io/Justresearch/llms.txt","en":"https://prostostone.github.io/Justresearch/en/llms.txt"}
Связи: monophenomenalism, model, working-map

## Поиск по работам
Быстрый переход от вопросов к разделам первоисточников и связанным материалам. Поисковый инструмент, не отдельное философское исследование.
ru: https://prostostone.github.io/search/
en: https://prostostone.github.io/search/
text_urls: {"ru":"https://prostostone.github.io/search/questions-ru.html","en":"https://prostostone.github.io/search/questions-en.html"}
llms: {"ru":"https://prostostone.github.io/search/llms.txt","en":"https://prostostone.github.io/search/llms.txt"}
Связи: monophenomenalism, model, working-map, phenomenon, second-reading, ordinary-life

## Репозитории и общие компоненты
Карта смыслов находится в корневом репозитории, не в отдельном map. Главный сайт публикует projects/catalog.json, portal-return.js, portal-search.css и portal-search.mjs. Официальная библиотека подключает общие скрипты портала. Search использует app.mjs и search.css, публикует questions-ru.html и questions-en.html. Mapobjections использует catalog.js, readings.js, map.js и style.css. Justresearch использует app.js и style.css. Second-reading использует journal.css; в текущем index.html есть выпуск 51. Objections хранит два исходных файла corpus.html и en/corpus.html с полными статьями; scripts/build_catalogue.py формирует интерактивные каталоги и отдельные канонические статьи. Исходные файлы исключены из индексации, но сохраняются для сборки и работы каталога. Сайт «Явление» собирается скриптом build.py из Markdown-файлов в content/ (русский) и content/en/ (английский); GitHub Pages публикует результат из dist/. Workspace читает Markdown и JSON напрямую.
