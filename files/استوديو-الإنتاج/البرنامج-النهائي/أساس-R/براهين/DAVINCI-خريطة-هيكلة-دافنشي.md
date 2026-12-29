<div dir="rtl">

# خريطة هيكلة DaVinci Resolve — أماكن الأدوات

بحث ويب عام في 21 ديسمبر 2026. الهيكلة وأماكن الأدوات وأحجامها الصغيرة فقط، بلا نسخ أصول أو شعارات أو أيقونات محمية. حكم المستخدم بلقطته هو الفيصل، ولا ادعاء مطابقة.

## الهيكل العام

- ثماني صفحات أسفل الشاشة بالترتيب: Media ثم Photo ثم Cut ثم Edit ثم Fusion ثم Color ثم Fairlight ثم Deliver، وهي مساحات عمل لمراحل متتابعة من اليسار إلى اليمين.
- أعلى كل صفحة شريط واجهة Interface Toolbar صغير بأزرار إظهار/إخفاء البانلات الخاصة بالصفحة، يسارًا أدوات التصفح والمكتبات ويمينًا Inspector والبيانات.
- العارض مهيمن في الأعلى/الوسط، وأدوات التشغيل Transport أسفل العارض لا فوق الصورة، وعداد الصوت شريط عمودي رفيع يمين العارض.
- التايملاين أسفل الشاشة في صفحات التحرير، وشريط أدوات التايملاين Timeline Toolbar صف رفيع فوق المسارات مباشرة.
- Inspector يمينًا دائمًا لخصائص المحدد، وMedia Pool وEffects Library يسارًا.

## الكي فريم — أين يفتح؟

نعم، يفتح بزر، وله ثلاثة أماكن متكاملة:

1. **داخل Inspector يمينًا**: زر معين صغير ◆ بجانب كل خاصية قابلة للكي فريم، يضيف/يحذف كي فريم عند المؤشر.
2. **داخل التايملاين نفسه**: زر صغير في الطرف الأيمن لشريط اسم الكليب المكيَّف يفتح مسارات كي فريم تحت الكليب، ولكل مسار زر منحنى Curve Editor ملتصق بالكليب. وفي الإصدارات الحديثة أيقونة Show Keyframe Tray في شريط أدوات التايملاين الرئيسي في Cut وEdit تفتح درج كي فريم أسفل/داخل التايملاين يتبع الكليب المحدد.
3. **بانل مستقل**: تبويب Keyframes أعلى يسار صفحتي Cut وEdit يفتح محرر كي فريم ومنحنى كاملًا، وفي Fusion زرا Spline وKeyframes في شريط الواجهة العلوي يفتحان بانليهما أسفل منطقة العقد، وفي Color محرر الكي فريم أسفل يمين بجانب Scopes.

الخلاصة لبرنامجنا: زر ◆ واضح في شريط أدوات التايملاين يفتح/يغلق درج كي فريم ملتصقًا بالتايملاين، وزر ◆ بجانب خصائص Inspector، وتبويب Keyframes أعلى منطقة العمل في Cut/Edit، وبانل Spline/Keyframes أسفل عقد Fusion.

## كل صفحة

### Media
يسارًا Media Storage للمجلدات، وسطًا العارض، أسفله Media Pool بعرض واسع مع Bins يسارها، ويمينًا Metadata وعدادات صوت. الاستيراد والتنظيم والمزامنة هنا.

### Photo
يسارًا Media Pool وEffects Library، وسطًا عارض مهيمن، يمينًا Inspector بتبويبات Raw/Photo/Effects/File وفيه Histogram وScopes وTransform وCropping، وأسفل الشاشة شريط فيلم Photo Album أفقي.

### Cut
أعلى يسار تبويبات Media Pool وSync Bin وTransitions وTitles وEffects، عارض واحد بأزرار وضع أعلى يساره: Source Clip وSource Tape وTimeline، وأدوات Tools أسفل يسار العارض، وتايملاين مزدوج أسفل: Overview كامل فوق وتفصيلي مكبر تحت، وأزرار إلحاق/إدراج/استبدال أسفل Media Pool.

### Edit
يسارًا Media Pool وEffects Library وEdit Index بأزرار الشريط العلوي، وسطًا عارضا Source وTimeline أو عارض واحد، أسفل العارض Transport وزر Tools أسفل يساره يفتح Transform/Crop/Dynamic Zoom، وعداد صوت رفيع أقصى اليمين، وInspector أعلى يمين بزر في الشريط العلوي، وتايملاين أسفل بعرض كامل وشريط أدواته فوق المسارات وفيه أدوات التحديد والشفرة والقص والسناب وShow Keyframe Tray.

### Fusion
أعلى الشاشة شريط واجهة بأزرار Media Pool وEffects Library وClips وNodes وSpline وKeyframes وMetadata وInspector، عارضان في الأعلى، شريط أدوات عقد شائعة فوق منطقة العقد، منطقة العقد Node Editor وسطًا/أسفل، Inspector يمينًا لخصائص العقدة المحددة، وSpline/Keyframes بانلان أسفل منطقة العقد يفتحان من الشريط العلوي، وشريط مصغرات كليبات أسفل العقد.

### Color
شريط واجهة علوي بأزرار Gallery وLUTs وMedia Pool وClips وTimeline وNodes وEffects وLightbox، يسارًا Gallery وLUTs، وسطًا العارض، يمينًا/أسفل يمين Node Editor، وأسفل العارض شريط مصغرات كليبات وتايملاين مصغر، وأسفل الشاشة باليتات: يسارًا Camera Raw وPrimaries Wheels وHDR وRGB Mixer، ووسطًا Curves وQualifier وPower Windows وTracker وBlur وKey وSizing، وأسفل يمين Keyframe Editor وScopes وInfo.

### Fairlight
شريط واجهة علوي بأزرار Media Pool وEffects Library وIndex وSound Library وMixer وMonitoring وInspector وMetadata، تايملاين صوتي مهيمن وسطًا/أسفل لا يُغلق، Mixer يمين التايملاين بقنوات وفيدرات، Monitoring وعدادات أعلى الشاشة مع عارض صغير، وInspector يمينًا لخصائص الكليب، وEffects Library يسارًا لتأثيرات الصوت.

### Deliver
يسارًا Render Settings بإعدادات الرندر وPresets أعلىها وزر Add to Render Queue أسفلها، وسطًا العارض وأدوات التشغيل أسفله، يمينًا Render Queue بقائمة المهام وStart Render، وأسفل الشاشة شريط مصغرات وتايملاين مصغر، وشريط واجهة علوي بأزرار إظهار/إخفاء الإعدادات والقائمة والمصغرات.

## المصادر

- https://2pop.calarts.edu/technicalsupport/davinci-resolve-interface/
- https://www.surfacedstudio.com/tutorials/davinci-resolve-21-beginner-tutorial/
- https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_New_Features_Guide.pdf
- https://davinciresolveclub.com/davinci-resolve-keyframes-curve-editor/
- https://www.provideocoalition.com/the-new-davinci-resolve-21-photo-page/
- https://www.blackmagicdesign.com/products/davinciresolve/fusion
- https://ltbits.github.io/davinci-resolve-manuals/DR16/DR16-RM-00-GettingStartedwithDaVinciResolve.pdf
- https://ltbits.github.io/davinci-resolve-manuals/DR17/DR17-RM-05%E2%80%93Edit.pdf

</div>
