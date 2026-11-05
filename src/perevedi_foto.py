"""«Переведи фото»: камера → распознавание текста → Google Переводчик → просмотр на весь экран.
Запуск: python3 src/perevedi_foto.py out.shortcut, затем shortcuts sign (см. build.sh)."""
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

PH, OCR, R, S, T, RR, CB, G2, G3 = (u() for _ in range(9))
COPY, SEND, DONE = "📋 Скопировать", "📤 Отправить…", "Готово"
A = [
  # 1. Фото с камеры → текст
  act("is.workflow.actions.takephoto", UUID=PH, WFCameraCaptureShowPreview=True, WFPhotoCount=1, WFCameraCaptureDevice="Back"),
  act("is.workflow.actions.extracttextfromimage", UUID=OCR, WFImage=var(att(PH, "Photo"))),
  # 2. Google Переводчик
  act("is.workflow.actions.downloadurl", UUID=R, Advanced=True, WFHTTPMethod="POST", WFHTTPBodyType="Form",
      WFURL="https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=ru&dt=t&dj=1",
      WFFormValues=dictfield([{"WFItemType": 0, "WFKey": tok("q"), "WFValue": tok(OBJ, att(OCR, "Text from Image"))}])),
  act("is.workflow.actions.getvalueforkey", UUID=S, WFGetDictionaryValueType="Value", WFDictionaryKey="sentences", WFInput=var(att(R, "Contents of URL"))),
  act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=0, WFInput=var(att(S, "Dictionary Value"))),
    act("is.workflow.actions.getvalueforkey", UUID=T, WFGetDictionaryValueType="Value", WFDictionaryKey="trans", WFInput=var(nv("Repeat Item"))),
  act("is.workflow.actions.repeat.each", GroupingIdentifier=G2, WFControlFlowMode=2, UUID=RR),
  act("is.workflow.actions.text.combine", UUID=CB, WFTextSeparator="Custom", WFTextCustomSeparator="", text=var(att(RR, "Repeat Results"))),
  act("is.workflow.actions.setvariable", WFVariableName="Перевод", WFInput=var(att(CB, "Combined Text"))),
  # 3. Показываем перевод на весь экран (кнопка «Поделиться» → скопировать / отправить)
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=0, WFCondition=100, WFInput=cond(nv("Перевод"))),
    act("is.workflow.actions.previewdocument", WFInput=var(nv("Перевод"))),   # полноэкранный просмотр с кнопкой «Поделиться»
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=1),
    act("is.workflow.actions.showresult", Text=tok("На фото не нашла текст. Попробуй снять ближе и ровнее.")),
  act("is.workflow.actions.conditional", GroupingIdentifier=G3, WFControlFlowMode=2),
]
wf = {
  "WFWorkflowActions": A, "WFWorkflowClientVersion": "2605.0.5",
  "WFWorkflowMinimumClientVersion": 900, "WFWorkflowMinimumClientVersionString": "900",
  "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4282601983, "WFWorkflowIconGlyphNumber": 59447},
  "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowTypes": [],
  "WFWorkflowOutputContentItemClasses": [], "WFWorkflowHasShortcutInputVariables": False,
}
with open(sys.argv[1], "wb") as f: plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
