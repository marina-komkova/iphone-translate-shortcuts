"""«Переведи»: скриншот (или текст из «Поделиться») → распознавание текста → фильтр строк → Google Переводчик → просмотр на весь экран.
Запуск: python3 src/perevedi.py out.shortcut, затем shortcuts sign (см. build.sh)."""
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

SH, OCR, R, S, T, RR, CB, G2, G3, SRC, R2, G4, MT, MC, NI, G0, SPL, GL, RU, NRU, GR, LT, NLT, GN, JN = (u() for _ in range(25))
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
  # 2. Google Переводчик: сначала автоопределение языка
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
  # 3. Собираем перевод из предложений
  act("is.workflow.actions.getvalueforkey", UUID=S, WFGetDictionaryValueType="Value", WFDictionaryKey="sentences", WFInput=var(nv("Ответ"))),
  act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=0, WFInput=var(att(S, "Dictionary Value"))),
    act("is.workflow.actions.getvalueforkey", UUID=T, WFGetDictionaryValueType="Value", WFDictionaryKey="trans", WFInput=var(nv("Repeat Item"))),
  act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=2, UUID=RR),
  act("is.workflow.actions.text.combine", UUID=CB, WFTextSeparator="Custom", WFTextCustomSeparator="", text=var(att(RR, "Repeat Results"))),
  # 4. Показываем на весь экран (кнопка «Поделиться» → скопировать / отправить)
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=0, WFCondition=100, WFInput=cond(att(CB, "Combined Text"))),
    act("is.workflow.actions.previewdocument", WFInput=var(att(CB, "Combined Text"))),
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=1),
    act("is.workflow.actions.showresult", Text=tok("Не нашла текст для перевода.")),
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=2),
  act("is.workflow.actions.output", WFOutput=tok("SRC=" + OBJ + "\nCB=" + OBJ, att(SRC, "Dictionary Value"), att(CB, "Combined Text"))),
]
wf = {
  "WFWorkflowActions": A, "WFWorkflowClientVersion": "2605.0.5",
  "WFWorkflowMinimumClientVersion": 900, "WFWorkflowMinimumClientVersionString": "900",
  "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59511},
  "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": ["WFStringContentItem", "WFRichTextContentItem"], "WFWorkflowTypes": ["ActionExtension"],
  "WFWorkflowOutputContentItemClasses": [], "WFWorkflowHasShortcutInputVariables": True,
}
with open(sys.argv[1], "wb") as f: plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
