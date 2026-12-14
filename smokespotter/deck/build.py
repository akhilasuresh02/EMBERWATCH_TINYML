import sys,os,json
sys.path.insert(0,'.decklibs')
from pptx import Presentation
from pptx.util import Inches as I,Pt
from pptx.enum.shapes import MSO_SHAPE as S
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR,MSO_AUTO_SIZE
from pptx.dml.color import RGBColor as RGB
from PIL import Image
from pathlib import Path
p=Presentation()
p.slide_width=I(13.333333);p.slide_height=I(7.5)
p.core_properties.title="EmberWatch | TinyThink Sprint"
p.core_properties.author="EmberWatch"
D='103A32'; G='176453'; W='FFFFFF'; BG='F5F6EF'; ink='14382F'; grey='47645C'; mint='DCECE3'; orange='FFAC6D'; red='A33523'; blush='FCE2D5'; light='C3DED1'
slides=[];voice=[]
def rect(x,y,w,h,c,kind=S.RECTANGLE):
 r=s.shapes.add_shape(kind,I(x),I(y),I(w),I(h));r.fill.solid();r.fill.fore_color.rgb=RGB.from_string(c);r.line.fill.background();return r
def t(x,y,w,h,txt,z=17,c=ink,b=False,align='left'):
 r=s.shapes.add_textbox(I(x),I(y),I(w),I(h));f=r.text_frame;f.clear();f.word_wrap=True;f.auto_size=MSO_AUTO_SIZE.NONE
 f.margin_top=f.margin_left=f.margin_right=f.margin_bottom=0;f.vertical_anchor=MSO_ANCHOR.MIDDLE
 a=f.paragraphs[0];a.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[align];a.space_before=a.space_after=Pt(0);a.line_spacing=1.03
 run=a.add_run();run.text=txt;run.font.name='Calibri';run.font.size=Pt(z);run.font.bold=b;run.font.color.rgb=RGB.from_string(c)
 return r
def pic(path,x,y,w,h):
 a,b=Image.open(path).size;r=s.shapes.add_picture(str(path),I(x),I(y),I(w),I(h))
 if a/b>w/h:r.crop_left=r.crop_right=(1-w*b/h/a)/2
 else:r.crop_top=r.crop_bottom=(1-h*a/w/b)/2
def start(part,title,src,dark=False):
 global s
 s=p.slides.add_slide(p.slide_layouts[6]);n=len(p.slides);rect(0,0,13.334,7.5,D if dark else BG)
 col=W if dark else ink
 t(.64,.32,11,.29,part,12,orange if dark else G,True)
 t(11.53,.32,1.1,.29,f'{n:02d}  /  15',11,light if dark else grey,True,'right')
 t(.62,.79,12.2,.74,title,31,col,True)
 rect(.65,6.91,12.02,.012,'47756A' if dark else 'C4D4C9')
 t(.65,6.97,10.55,.32,src,10.5,light if dark else grey)
 t(11.2,6.97,1.46,.32,'EmberWatch',12,orange if dark else G,True,'right')
def note(line,extra=''):
 voice.append(line);s.notes_slide.notes_text_frame.text=line+'\n\n'+extra
def para(x,y,w,title,body,h=.8):
 t(x,y,w,.35,title,18,G,True);t(x,y+.4,w,h,body,16,ink)
def strip(msg,y=6.02):
 rect(.65,y,12,.66,D);t(.88,y+.02,11.55,.6,msg,15,W,True)
def table(x,y,widths,rows,ht=.63,z=16,mark=()):
 for i,row in enumerate(rows):
  l=x
  for j,(width,label) in enumerate(zip(widths,row)):
   color=D if not i else (blush if (i,j) in mark else (mint if i%2 else W))
   rect(l,y+i*ht,width-.018,ht-.022,color)
   t(l+.09,y+i*ht,width-.18,ht-.02,label,z if i else z-1,W if not i else red if (i,j) in mark else ink,not i or not j or (i,j) in mark,'left' if j==0 else 'center')
   l+=width
def item(x,y,w,a,b,dark=False):
 t(x,y,w,.52,a,27,orange if dark else G,True);t(x,y+.58,w,.66,b,15,W if dark else ink)
def crop(name,box):
 f='deck/'+name+'crop.png';Image.open('deck/'+name+'.png').crop(box).save(f);return f
start('TINYTHINK SPRINT    /    TINYML FOR GOOD','', 'Vision classification    •    TensorFlow Lite Micro    •    ESP32 simulation',True)
pic('data/fire.jpg',7.14,0,6.2,7.5)
rect(7.07,0,.07,7.5,orange)
t(.62,1.65,6.35,1.08,'EmberWatch',54,W,True)
t(.68,2.89,6,1.14,'Fire and smoke detection\non a simulated ESP32',27,light)
rect(.7,4.51,.88,.06,orange)
t(.7,4.88,5.92,.94,'Can a 19 KB model turn a camera frame into a local warning?',20,W,True)
t(.7,6.2,6,.39,'SDG 13    /    Climate Action',14,orange,True)
note('A camera can show a fire, but someone has to notice it. Ember Watch tests whether a model smaller than twenty kilobytes can recognize smoke or flames and trigger a local warning.', 'Open with the recorded example. The board is simulated in Wokwi. This prototype is for education and cannot replace certified alarms.')
start('01 A    /    CO1     •     PROBLEM AND IMPACT','Why put the decision near the camera?','UN Sustainable Development Goal 13 • Target 13.3   |   sdgs.un.org/goals/goal13')
para(.68,1.88,5.74,'Who needs the warning?','A ranger or campus caretaker watching a wooded boundary may miss a small plume while checking several camera feeds.',1.14)
para(.68,3.64,5.74,'Primary constraint · bandwidth','An edge camera could classify frames locally and send a short alert over a weak connection. The prototype still sends pixels from a laptop.',1.3)
rect(6.93,1.84,5.72,3.95,D)
t(7.25,2.06,5.1,.49,'SDG 13   /   Climate Action',23,orange,True)
t(7.25,2.64,5.05,.95,'Target 13.3 calls for stronger climate education, awareness and early warning skills.',16,W)
t(7.25,3.89,5.05,.49,'How EmberWatch helps',23,orange,True)
t(7.25,4.53,5.1,.95,'The demo teaches how early warnings work and why wildfire alerts can fail.',16,W)
strip('At 1 frame per second, 96 × 96 grayscale uses 9,216 bytes/s before any transmission overhead.')
note('Imagine a ranger watching several forest boundaries with poor connectivity. Local inference could send a short alert instead of a continuous stream. Goal Thirteen calls for climate education. Ember Watch helps learners understand early warnings and their limits.')
start('01 A    /    CO1     •     SYSTEM DESIGN','From labelled images to an audible alarm','Sources • Colab training notebook, cells 9–18   /   pc/dashboard.py   /   esp32_sim/src/main.cpp')
for i,(head,sub) in enumerate([('01   Data','Kaggle images\nClean and split'),('02   Features','Grayscale\n96 × 96 pixels'),('03   Train','Compact CNN\n3 class scores'),('04   Optimise','TFLite export\nFull INT8'),('05   Deploy','ESP32\nTFLite Micro'),('06   Act','LED, buzzer\nand screen')]):
 x=.65+2.035*i
 rect(x,2,1.82,1.87,D if i in (3,4) else mint)
 t(x+.05,2.22,1.72,.42,head,14.3,orange if i in (3,4) else G,True,'center')
 t(x+.06,2.81,1.7,.78,sub,14,W if i in (3,4) else ink,False,'center')
 if i<5:rect(x+1.835,2.82,.18,.23,G,S.RIGHT_ARROW)
para(.67,4.32,5.66,'Fast path · laptop','OpenCV reads the input. The laptop runs the INT8 model and displays scores and precautions.',1.02)
para(6.77,4.32,5.9,'Embedded path · Wokwi','Python sends the latest frame over virtual serial. The simulated ESP32 runs its own inference and drives the circuit.',1.02)
strip('The two paths sample at different rates. The dashboard labels their results separately.')
note('Training starts with labelled photographs. We resize them, train a compact classifier, and export integer weights. During a demonstration, the laptop gives immediate feedback while a simulated controller independently classifies the latest frame.')
start('01 A    /    CO1     •     DATASET','Cleaning the original split prevented exact duplicates','Kaggle • amerzishminha/forest-fire-smoke-and-non-fire-image-dataset    |    Notebook cells 7–12')
item(.69,1.75,3.7,'6,696','Hash groups appeared in both original partitions.')
item(4.81,1.75,3.63,'109','Conflicting label groups were excluded entirely.')
item(8.8,1.75,3.7,'29,596','Unique images remained after SHA-256 deduplication.')
table(.65,3.3,[2.9,2.25,2.2,2.2,2.45],[['Partition','Non-fire','Smoke','Fire','Total'],['Training    70%','7,622','7,663','5,432','20,717'],['Validation    15%','1,633','1,642','1,164','4,439'],['Test    15%','1,634','1,642','1,164','4,440']],.57)
t(.68,5.86,12,.8,'Both splits used stratified sampling with seed 42. Similar scenes or neighbouring frames may still cross partitions because hashing only catches identical files.',16,grey)
note('The original split shared over six thousand groups of identical files. We hashed the images, removed conflicting labels and kept one copy per hash. Stratification preserved class proportions. Similar scenes could still cross the split.')
start('01 A + C    /    CO1 + CO3     •     TRAINING','A 96 × 96 grayscale image feeds an 11,243-parameter CNN','Notebook cells 11–13 • TensorFlow / Keras   |   Detailed layer counts in the appendix')
table(.65,1.85,[3.02,1.86,1.59],[['Stage','Output','Weights¹'],['3 × 3 conv, stride 2','48² × 8','80'],['Depthwise + 1 × 1','24² × 16','224'],['Depthwise + 1 × 1','12² × 24','568'],['Flatten + softmax','3 scores','10,371']],.64,15)
t(.68,5.15,6.4,.55,'¹ Includes biases. Each depthwise stage uses stride 2.',13,grey)
para(7.52,1.8,5.08,'Feature pipeline','Correct orientation, convert to grayscale, resize with Lanczos and divide pixels by 255 for training.',1.03)
para(7.52,3.3,5.08,'Why this design?','One channel cuts input size by two thirds. Depthwise filters learn spatial patterns. Pointwise layers mix channels.',1.18)
para(7.52,4.94,5.08,'Training','Adam at 0.001, batch 64, weighted cross-entropy. Best validation loss at epoch 13 of 15.',1.08)
strip('Fire had fewer examples, so its loss weight was 1.27 versus about 0.90 for each other class.',6.13)
note('Each frame becomes a grayscale image. The network separates spatial filtering from channel mixing to reduce computation. Fire has fewer training examples, so we increased its loss weight. Validation loss selected epoch thirteen.')
start('01 B    /    CO2     •     TFLITE OPTIMISATION','INT8 saves 61.55% of storage at a small accuracy cost','Notebook cells 15, 17–19   |   Sizes verified from both .tflite files • KB here means 1,024 bytes')
table(.65,1.92,[2.46,1.96,2.06,1.87,1.92,1.73],[['Export','Size','Test acc.','Mean','Median','P95'],['Float32','49.27 KB','88.90%*','0.520 ms','0.082 ms','0.134 ms'],['Full INT8','18.95 KB','88.63%','0.791 ms','0.176 ms','6.210 ms']],.69,16,[(2,1)])
t(.68,4.1,12,.68,'* Float32 accuracy comes from the source Keras checkpoint. The notebook timed both TFLite exports on one CPU thread using 100 warm-ups and 1,000 runs of the same test image.',14,grey)
para(.68,5,5.72,'Conversion','Export the best checkpoint directly for Float32. For INT8, calibrate with 500 training images and require integer ops, input and output.',1.25)
para(6.89,5,5.73,'Deployment choice','INT8 saves 31,056 bytes and loses 0.27 percentage points. Its CPU mean is slower. We chose it for the smaller embedded footprint.',1.25)
note('We converted the same checkpoint twice. Integer calibration used five hundred training examples. The deployed file is sixty two percent smaller. Mean CPU latency increased, so storage savings drove the decision.', 'The float accuracy is a Keras baseline. Run the full held-out arrays through the exported Float32 interpreter before claiming independent TFLite accuracy. The test arrays are absent locally.')
start('01 C    /    CO3     •     MODEL EVALUATION','175 fire images were classified as non-fire','INT8 TFLite • 4,440 held-out images   |   Notebook cell 17 • Rows are actual classes and columns are predictions')
t(.66,1.85,5.84,.45,'Confusion matrix   /   counts',18,G,True)
t(6.92,1.85,5.7,.45,'Per-class performance   /   %',18,G,True)
table(.65,2.47,[1.43,1.57,1.45,1.37],[['Actual ↓','Non-fire','Smoke','Fire'],['Non-fire','1,490','21','123'],['Smoke','73','1,478','91'],['Fire','175','22','967']],.68,15,[(3,1)])
table(6.92,2.47,[1.47,1.56,1.4,1.32],[['Class','Precision','Recall','F1'],['Non-fire','85.73','91.19','88.37'],['Smoke','97.17','90.01','93.46'],['Fire','81.88','83.08','82.47']],.68,14.5,[(3,2)])
t(.68,5.4,11.98,.53,'Overall accuracy  88.63%      /      Macro F1  88.10%      /      Fire predicted as non-fire  15.03%',17,G,True)
strip('A missed fire could delay evacuation. These are image class errors. Alarm misses need a separate sequence test.')
note('The confusion matrix shows why overall accuracy can mislead. Of eleven hundred and sixty four fire images, one hundred and seventy five were labelled non fire. That error could delay action. Alarm performance needs separate video testing.')
start('01 C    /    CO3     •     HARD CASES','A wrong class can still trigger a warning','Measured Wokwi results • data/normal.jpg, smoke.jpg and fire.jpg   |   Frame scores are model outputs')
for i,(name,head,label,col) in enumerate([('normal','Non-fire sample','CLEAR   /   97.27% non-fire',G),('smoke','Smoke sample','FIRE   /   80.47% fire',red),('fire','Fire sample','FIRE   /   95.31% fire',red)]):
 x=.65+i*4.08
 pic('data/'+name+'.jpg',x,1.8,3.84,2.13)
 t(x,4.04,3.86,.39,head,18,ink,True)
 t(x,4.48,3.91,.45,label,15,col,True)
t(.68,5.12,12,.64,'A photo triggers a warning if smoke + fire reaches 0.60. A stream needs three hits in five frames. The higher accumulated hazard score determines the label.',16,ink)
strip('The smoke sample raised an alert but received the wrong label. Test fog, glare and small flames separately.')
note('Here is a real mistake. The smoke photo was called fire. The alert still sounded in the application logic because smoke and fire scores are added. Video voting suppresses brief spikes but can delay a warning.'.replace('The alert still sounded in the application logic','The warning still triggered'))
start('01 D    /    CO4     •     EMBEDDED DEPLOYMENT','What runs on the simulated ESP32?','ESP32 Dev Module • PlatformIO 6.10.0 platform package • Arduino • Chirale TensorFlow Lite Micro 2.0.0',True)
item(.68,1.85,3.68,'19,400 bytes','INT8 FlatBuffer compiled into a C header',True)
item(4.8,1.85,3.64,'30,164 bytes','Tensor arena used from 81,920 bytes reserved',True)
item(8.9,1.85,3.68,'266,332 bytes','Free heap reported at startup in the recorded run',True)
rect(.65,3.42,12,2.88,'1C5146')
for j,(h,b) in enumerate([('01   Receive','A 96 × 96 frame arrives over virtual serial. Four 2,304-byte blocks replace 36 smaller blocks.'),('02   Quantise','INT8 input = pixel − 128. The interpreter allocates tensors once and invokes eight registered operators.'),('03   Decide','Score = (output + 128) / 256. Firmware updates the LEDs and buzzer, then returns scores and timing.')]):
 x=.94+3.94*j;t(x,3.73,3.65,.45,h,19,orange,True);t(x,4.34,3.48,1.62,b,16,W)
note('The ESP thirty two loads the integer model from a C header. Its tensor arena used about thirty kilobytes. The firmware shifts pixels into signed bytes, runs inference, and converts the three outputs back into scores.', 'Boot figures come from the recorded READY line before the larger serial buffer. The final build adds receive buffering. The arena is separate from model storage and heap.')
start('01 D + E    /    CO4 + CO5     •     DEMONSTRATION','A recorded camera clip drives two independent paths','Input • data/fire_demo.mp4, 640 × 360   |   Upload a new camera clip during the assessment to demonstrate freshness.')
import cv2
cap=cv2.VideoCapture('data/fire_demo.mp4')
ok,im=cap.read();cap.release()
cv2.imwrite('deck/frame.png',im)
pic('deck/frame.png',.65,1.92,6.8,3.825)
t(.66,5.88,6.84,.68,'Recorded demo input   /   The Windows camera was unavailable during testing.',14,grey)
para(7.89,1.9,4.76,'1   Sense','Choose Demo video or upload a short, freshly recorded MP4. The laptop reads the latest frame.',1.1)
para(7.89,3.48,4.76,'2   Infer','Compare the laptop score with the Wokwi result. The simulator samples fewer frames.',1.04)
para(7.89,5.05,4.76,'3   Act','Check the dashboard alert and red LED. Select Stop & clear to reset the circuit.',1)
note('This is the recorded input used for the demo. Each frame is reduced to ninety six pixels per side. Watch the laptop respond first, then compare the separate board result as serial transfers complete.', 'The video shows the supplied clip. For a fresh sensor demonstration, record a safe scene or a display showing prerecorded footage with a phone and upload the new MP4. No physical board or live webcam was verified.')
start('01 D + E    /    CO4 + CO5     •     OBSERVED OUTPUT','The fire image produced a red alert on both paths','Actual dashboard capture and Wokwi serial output • fire.jpg   |   Timing includes simulator overhead unless identified as inference')
pic(crop('fire',(109,75,1238,1035)),.65,1.69,5.98,5.08)
t(7,1.85,5.38,.36,'FIRE IMAGE    /    BOARD RESPONSE',13,G,True)
t(7,2.27,5.49,.7,'95.31% fire',32,red,True)
t(7,3.06,5.5,.98,'ESP32 inference took 649.93 ms. The full simulated round trip took 4.08 s. The laptop scored the same image at 95.70% fire.',16,ink)
for i,(name,desc,col) in enumerate([('CLEAR','Green LED   /   buzzer off',G),('SMOKE','Yellow LED   /   1 kHz tone','D59814'),('FIRE','Red LED   /   2 kHz tone',red)]):
 y=4.29+.51*i;rect(7.03,y+.09,.22,.22,col,S.OVAL);t(7.42,y,1.28,.39,name,15,ink,True);t(8.73,y,3.9,.39,desc,15,ink)
t(7,5.98,5.59,.67,'The screen shows evacuation advice and India’s emergency number, 112.',14,grey)
note('On this fire photograph, both paths raised an alert. The board returned a fire score above ninety five percent. Inference took about six hundred and fifty milliseconds, while the full simulated exchange took just over four seconds.')
start('01 E    /    CO5     •     CONCLUSION AND VIVA','What would make the warning more reliable?','Educational prototype • Keep certified smoke alarms in use. Never wait for a prediction before acting on signs of fire.')
para(.69,1.83,5.7,'What the prototype demonstrates','An INT8 vision model fits in the simulator, processes external frames and controls a warning circuit. Each result can be checked against the laptop.',1.42)
para(.69,3.95,5.7,'Responsible use','A missed flame could delay escape. Frequent false alarms can erode trust. Obtain permission before filming and keep test footage private.',1.34)
rect(6.83,1.8,5.82,3.99,D)
t(7.16,2.05,5.13,.48,'Next experiment',22,orange,True)
t(7.16,2.79,5.02,2.48,'Build a test set from new camera locations. Group all frames from each scene together. Tune the threshold on validation clips, then measure missed incidents, false alerts per hour and time to first warning on held-out clips.',17,W)
strip('The simulator demonstrates feasibility. Real hardware, live camera reliability and energy use remain unverified.')
note('This prototype demonstrates on device classification and action. Its biggest risk is a missed fire. Next, test unseen locations and measure missed incidents, false alerts per hour and warning delay. Always rely on certified smoke alarms.')
start('APPENDIX    /    CO1 + CO2     •     TECHNICAL VIVA','Where do the 11,243 parameters come from?','Convolution counts include one bias per output channel. Each hidden layer uses ReLU. The output uses softmax.')
table(.65,1.8,[3.09,2.35,4.42,2.15],[['Layer','Output','Parameter calculation','Count'],['3 × 3 convolution','48 × 48 × 8','(3 × 3 × 1 + 1) × 8','80'],['Depthwise 3 × 3','24 × 24 × 8','(3 × 3 + 1) × 8','80'],['Pointwise 1 × 1','24 × 24 × 16','(8 + 1) × 16','144'],['Depthwise 3 × 3','12 × 12 × 16','(3 × 3 + 1) × 16','160'],['Pointwise 1 × 1','12 × 12 × 24','(16 + 1) × 24','408'],['Flatten → dense','3','(3,456 + 1) × 3','10,371']],.55,15)
t(.68,5.88,12,.84,'The dense layer holds 92.2% of the parameters. Flattening keeps spatial information. Global average pooling could shrink the classifier, but it would need retraining and a fresh accuracy test.',16,G,True)
note('The parameter total includes biases. Flattening itself has no trainable weights. Stride two reduces spatial resolution. A three way softmax gives a normalized score for each label.')
start('APPENDIX    /    CO4 + CO5     •     LIVE DEMO AND DEBUGGING','How to reproduce the demonstration','Project files • esp32_sim/src/main.cpp, wokwi.toml, diagram.json, pc/esp32_link.py and pc/dashboard.py')
para(.68,1.75,5.77,'Start the simulation','Open esp32_sim in VS Code. Start Wokwi, keep its tab visible and confirm READY. The serial bridge listens on localhost port 4000.',1.18)
para(.68,3.41,5.78,'Start the dashboard','From smokespotter, run the command below once. Open localhost:5000 and upload a fresh phone recording. Compare normal and fire samples.',1.24)
rect(.68,5.27,5.79,.71,D);t(.81,5.3,5.6,.6,r'.\.venv\Scripts\python.exe pc\dashboard.py --esp32',13,W,True)
para(6.97,1.75,5.63,'Resolver · eight operations','Conv2D, DepthwiseConv2D, Shape, StridedSlice, Pack, Reshape, FullyConnected and Softmax.',1.04)
para(6.97,3.22,5.69,'Failures and fixes','LEDC errors stopped after configuring PWM before tone changes. An inactive simulator tab caused serial timeouts. Restoring Wokwi and retrying returned predictions.',1.43)
t(6.98,5.36,5.6,.94,'Windows reported no camera. Use a recorded input and disclose its source. Confirm simulation approval with the examiner.',14,red,True)
note('Use the model header compiled into firmware.bin. The ESP32 virtual board is an esp32dev configuration. GPIO 25, 26 and 27 drive green, yellow and red. GPIO 14 drives the buzzer. Keep Wokwi visible throughout the run.')
start('APPENDIX    /    EVIDENCE AND ATTRIBUTION','Evidence behind the results','Presentation and narration cover CO1–CO5 • Each outcome carries 6 marks out of 30.')
for i,(h,b) in enumerate([('Data and training','Kaggle • amerzishminha/forest-fire-smoke-and-non-fire-image-dataset\nUntitled2.ipynb, cells 7–13. Split audit, preprocessing, Keras training and model selection.'),('Model evaluation','Notebook cells 15–19. Conversion, test reports, confusion matrices and CPU benchmark. The original test arrays were unavailable for an independent rerun.'),('Deployment and demo','SmokeSpotter_INT8.tflite and SmokeSpotter_Float32.tflite. Wokwi traces and EmberWatch captures from the supplied sample files. The demo clip is provided project media.'),('SDG 13 and guidance','sdgs.un.org/goals/goal13   •   india.gov.in/directory/helpline\nAmerican Red Cross, “What To Do If A Fire Starts”. Emergency information applies to India.'),('Tools and assistance','TensorFlow, LiteRT, OpenCV, Pillow, PlatformIO, Chirale TFLite Micro and Wokwi. Claude assisted the original kit. OpenAI Codex assisted with implementation, tests and presentation. The video uses a synthetic voice.')]):
 y=1.74+i*.997;t(.67,y,2.75,.84,h,15,G,True);t(3.46,y,9.13,.86,b,13.7,ink)
note('Notebook cell numbers start at zero. Where the deck reports new measurements, they come from a local run of the supplied project. The confusion matrix describes per image argmax results and cannot be used to claim event-level sensitivity. The video is a narrated walkthrough.')
p.save('../EmberWatch_SDG13.pptx')
Path('deck/voice.json').write_text(json.dumps(voice[:12]),encoding='utf8')

