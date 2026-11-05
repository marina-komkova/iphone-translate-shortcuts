"""«Переведи ИИ»: скриншот (или текст из «Поделиться») → распознавание текста → фильтр строк → Gemini (чистый перевод);
если Gemini не ответил — Google Переводчик. Ключ Gemini спрашивается при установке команды.
Запуск: python3 src/perevedi_ai.py out.shortcut, затем shortcuts sign (см. build.sh)."""
import plistlib, uuid, sys
OBJ = "￼"
def u(): return str(uuid.uuid4()).upper()
def att(uid, name): return {"Type": "ActionOutput", "OutputUUID": uid, "OutputName": name}
def nv(name): return {"Type": "Variable", "VariableName": name}
def var(a): return {"Value": a, "WFSerializationType": "WFTextTokenAttachment"}
def tok(s, *atts):
    ranges, i = {}, 0
    for pos, ch in enumerate(s):
        if ch == OBJ: ranges["{%d, 1}" % pos] = atts[i]; i += 1
    v = {"string": s}
    if ranges: v["attachmentsByRange"] = ranges
    return {"Value": v, "WFSerializationType": "WFTextTokenString"}
def act(ident, **p): return {"WFWorkflowActionIdentifier": ident, "WFWorkflowActionParameters": p}
def cond(a): return {"Type": "Variable", "Variable": var(a)}
def dictfield(items): return {"Value": {"WFDictionaryFieldValueItems": items}, "WFSerializationType": "WFDictionaryFieldValue"}

SH, OCR, R, S, T, RR, CB, G2, G3, SRC, R2, G4, MT, MC, NI, G0, SPL, GL, RU, NRU, GR, LT, NLT, GN, JN, KEY, PD, PJ, GR2, GE, GG, GT, PJF, GRF, GEF, GF = (u() for _ in range(36))
A = [
  # 1. Откуда берём текст: меню «Поделиться» или скриншот
  act("is.workflow.actions.count", UUID=NI, WFCountType="Characters", Input=var({"Type": "ExtensionInput"})),        # пришёл ли текст из «Поделиться»
  act("is.workflow.actions.conditional", GroupingIdentifier=G0, WFControlFlowMode=0, WFCondition=2, WFNumberValue="0", WFInput=cond(att(NI, "Count"))),
    act("is.workflow.actions.setvariable", WFVariableName="Исходный текст", WFInput=var({"Type": "ExtensionInput"})),
  act("is.workflow.actions.conditional", GroupingIdentifier=G0, WFControlFlowMode=1),
      act("is.workflow.actions.takescreenshot", UUID=SH),                                     # скриншот (в Фото не сохраняется)
      act("is.workflow.actions.extracttextfromimage", UUID=OCR, WFImage=var(att(SH, "Screenshot"))),
      # фильтр строк: выкидываем мусор (меньше 3 букв) и строки интерфейса с чисто русскими буквами
      act("is.workflow.actions.text.split", UUID=SPL, WFTextSeparator="New Lines", text=var(att(OCR, "Text from Image"))),
      act("is.workflow.actions.repeat.each", GroupingIdentifier=GL, WFControlFlowMode=0, WFInput=var(att(SPL, "Split Text"))),
        act("is.workflow.actions.text.replace", UUID=RU, WFInput=tok(OBJ, nv("Repeat Item")), WFReplaceTextFind="[^ыэъёщйяюЫЭЪЁЩЙЯЮ]",
            WFReplaceTextReplace="", WFReplaceTextCaseSensitive=True, WFReplaceTextRegularExpression=True),
        act("is.workflow.actions.count", UUID=NRU, WFCountType="Characters", Input=var(att(RU, "Updated Text"))),
        act("is.workflow.actions.conditional", GroupingIdentifier=GR, WFControlFlowMode=0, WFCondition=2, WFNumberValue="0", WFInput=cond(att(NRU, "Count"))),
          # строка русская — пропускаем
        act("is.workflow.actions.conditional", GroupingIdentifier=GR, WFControlFlowMode=1),
          act("is.workflow.actions.text.replace", UUID=LT, WFInput=tok(OBJ, nv("Repeat Item")), WFReplaceTextFind="[^\\p{L}]",
              WFReplaceTextReplace="", WFReplaceTextCaseSensitive=True, WFReplaceTextRegularExpression=True),
          act("is.workflow.actions.count", UUID=NLT, WFCountType="Characters", Input=var(att(LT, "Updated Text"))),
          act("is.workflow.actions.conditional", GroupingIdentifier=GN, WFControlFlowMode=0, WFCondition=2, WFNumberValue="2", WFInput=cond(att(NLT, "Count"))),
            act("is.workflow.actions.appendvariable", WFVariableName="Строки", WFInput=var(nv("Repeat Item"))),   # хорошая строка
          act("is.workflow.actions.conditional", GroupingIdentifier=GN, WFControlFlowMode=2),
        act("is.workflow.actions.conditional", GroupingIdentifier=GR, WFControlFlowMode=2),
      act("is.workflow.actions.repeat.each", GroupingIdentifier=GL, WFControlFlowMode=2),
      act("is.workflow.actions.text.combine", UUID=JN, WFTextSeparator="New Lines", text=var(nv("Строки"))),
      act("is.workflow.actions.setvariable", WFVariableName="Исходный текст", WFInput=var(att(JN, "Combined Text"))),
  act("is.workflow.actions.conditional", GroupingIdentifier=G0, WFControlFlowMode=2),
  # 2. Сразу ИИ: чистый перевод
    act("is.workflow.actions.gettext", UUID=KEY, WFTextActionText=tok("")),                       # ключ Gemini (спросит при установке)
    act("is.workflow.actions.dictionary", UUID=PD, WFItems=dictfield([{"WFItemType": 0, "WFKey": tok("text"),
        "WFValue": tok("Переведи на русский текст со скриншота телефона. Переводи только основное содержимое, пропусти мусор интерфейса (меню, кнопки, время, названия приложений и вкладок, обрывки слов). Склей строки, разорванные переносом. Если строка уже на русском — оставь как есть. Обращение к человеку — на «вы». Верни только готовый перевод, без пояснений.\n\nТекст:\n\ufffc", nv("Исходный текст"))}])),
    act("is.workflow.actions.gettext", UUID=PJ, WFTextActionText=tok('{"contents":[{"parts":[' + OBJ + ']}]}', att(PD, "Dictionary"))),
    act("is.workflow.actions.gettext", UUID=PJF, WFTextActionText=tok('{"contents":[{"parts":[' + OBJ + ']}],"generationConfig":{"thinkingConfig":{"thinkingLevel":"minimal"}}}', att(PD, "Dictionary"))),
    act("is.workflow.actions.downloadurl", UUID=GRF, Advanced=True, ShowHeaders=True, WFHTTPMethod="POST", WFHTTPBodyType="File",
        WFURL="https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
        WFRequestVariable=var(att(PJF, "Text")),
        WFHTTPHeaders=dictfield([{"WFItemType": 0, "WFKey": tok("Content-Type"), "WFValue": tok("application/json")}, {"WFItemType": 0, "WFKey": tok("x-goog-api-key"), "WFValue": tok(OBJ, att(KEY, "Text"))}])),
    act("is.workflow.actions.setvariable", WFVariableName="Ответ ИИ", WFInput=var(att(GRF, "Contents of URL"))),
    act("is.workflow.actions.getvalueforkey", UUID=GEF, WFGetDictionaryValueType="Value", WFDictionaryKey="error", WFInput=var(att(GRF, "Contents of URL"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=GF, WFControlFlowMode=0, WFCondition=100, WFInput=cond(att(GEF, "Dictionary Value"))),  # не понял настройку → обычный запрос
      act("is.workflow.actions.downloadurl", UUID=GR2, Advanced=True, ShowHeaders=True, WFHTTPMethod="POST", WFHTTPBodyType="File",
        WFURL="https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
        WFRequestVariable=var(att(PJ, "Text")),
        WFHTTPHeaders=dictfield([{"WFItemType": 0, "WFKey": tok("Content-Type"), "WFValue": tok("application/json")}, {"WFItemType": 0, "WFKey": tok("x-goog-api-key"), "WFValue": tok(OBJ, att(KEY, "Text"))}])),
      act("is.workflow.actions.setvariable", WFVariableName="Ответ ИИ", WFInput=var(att(GR2, "Contents of URL"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=GF, WFControlFlowMode=2),
    act("is.workflow.actions.getvalueforkey", UUID=GE, WFGetDictionaryValueType="Value", WFDictionaryKey="error", WFInput=var(nv("Ответ ИИ"))),
  act("is.workflow.actions.conditional", GroupingIdentifier=GG, WFControlFlowMode=0, WFCondition=100, WFInput=cond(att(GE, "Dictionary Value"))),  # Gemini не ответил → Google
    # 3. Запасной путь — Google Переводчик: сначала автоопределение языка
    act("is.workflow.actions.downloadurl", UUID=R, Advanced=True, WFHTTPMethod="POST", WFHTTPBodyType="Form",
        WFURL="https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=ru&dt=t&dj=1",
        WFFormValues=dictfield([{"WFItemType": 0, "WFKey": tok("q"), "WFValue": tok(OBJ, nv("Исходный текст"))}])),
    act("is.workflow.actions.getvalueforkey", UUID=SRC, WFGetDictionaryValueType="Value", WFDictionaryKey="src", WFInput=var(att(R, "Contents of URL"))),
    act("is.workflow.actions.setvariable", WFVariableName="Ответ", WFInput=var(att(R, "Contents of URL"))),
    # если Google решил, что текст русский (смешанный экран) — переводим ещё раз как сербский
    act("is.workflow.actions.dictionary", UUID=MT, WFItems=dictfield([{"WFItemType": 0, "WFKey": tok("ru"), "WFValue": tok("1")}])),  # {ru: 1}
    act("is.workflow.actions.getvalueforkey", UUID=MC, WFGetDictionaryValueType="Value", WFDictionaryKey=tok(OBJ, att(SRC, "Dictionary Value")), WFInput=var(att(MT, "Dictionary"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=G4, WFControlFlowMode=0, WFCondition=100, WFInput=cond(att(MC, "Dictionary Value"))),  # язык = ru?
      act("is.workflow.actions.downloadurl", UUID=R2, Advanced=True, WFHTTPMethod="POST", WFHTTPBodyType="Form",
          WFURL="https://translate.googleapis.com/translate_a/single?client=gtx&sl=sr&tl=ru&dt=t&dj=1",
          WFFormValues=dictfield([{"WFItemType": 0, "WFKey": tok("q"), "WFValue": tok(OBJ, nv("Исходный текст"))}])),
      act("is.workflow.actions.setvariable", WFVariableName="Ответ", WFInput=var(att(R2, "Contents of URL"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=G4, WFControlFlowMode=2),
    # собираем перевод из предложений
    act("is.workflow.actions.getvalueforkey", UUID=S, WFGetDictionaryValueType="Value", WFDictionaryKey="sentences", WFInput=var(nv("Ответ"))),
    act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=0, WFInput=var(att(S, "Dictionary Value"))),
      act("is.workflow.actions.getvalueforkey", UUID=T, WFGetDictionaryValueType="Value", WFDictionaryKey="trans", WFInput=var(nv("Repeat Item"))),
    act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=2, UUID=RR),
    act("is.workflow.actions.text.combine", UUID=CB, WFTextSeparator="Custom", WFTextCustomSeparator="", text=var(att(RR, "Repeat Results"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=0, WFCondition=100, WFInput=cond(att(CB, "Combined Text"))),
      act("is.workflow.actions.previewdocument", WFInput=var(att(CB, "Combined Text"))),
    act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=1),
      act("is.workflow.actions.showresult", Text=tok("Не нашла текст для перевода.")),
    act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=2),
  act("is.workflow.actions.conditional", GroupingIdentifier=GG, WFControlFlowMode=1),
      act("is.workflow.actions.getvalueforkey", UUID=GT, WFGetDictionaryValueType="Value", WFDictionaryKey="candidates.1.content.parts.1.text", WFInput=var(nv("Ответ ИИ"))),
      act("is.workflow.actions.previewdocument", WFInput=var(att(GT, "Dictionary Value"))),
  act("is.workflow.actions.conditional", GroupingIdentifier=GG, WFControlFlowMode=2),
  act("is.workflow.actions.output", WFOutput=tok("AI=" + OBJ, nv("Ответ ИИ"))),
]
wf = {
  "WFWorkflowActions": A, "WFWorkflowClientVersion": "2605.0.5",
  "WFWorkflowMinimumClientVersion": 900, "WFWorkflowMinimumClientVersionString": "900",
  "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59511},
  "WFWorkflowImportQuestions": [{"ActionIndex": [i for i, a in enumerate(A) if a["WFWorkflowActionParameters"].get("UUID") == KEY][0], "Category": "Parameter", "DefaultValue": "", "ParameterKey": "WFTextActionText", "Text": "Вставь свой API-ключ Gemini (aistudio.google.com/apikey)"}], "WFWorkflowInputContentItemClasses": ["WFStringContentItem", "WFRichTextContentItem"], "WFWorkflowTypes": ["ActionExtension"],
  "WFWorkflowOutputContentItemClasses": [], "WFWorkflowHasShortcutInputVariables": True,
}
with open(sys.argv[1], "wb") as f: plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
