import type { LocaleId } from './types';

export interface CopyBundle {
  dir: 'ltr' | 'rtl';
  lang: string;
  appTitle: string;
  appSubtitle: string;
  modeMock: string;
  modeLive: string;
  mockBadge: string;
  offlineBanner: string;
  retryLive: string;
  switchToMock: string;
  tabConvert: string;
  tabGallery: string;
  uploadLabel: string;
  uploadButton: string;
  uploadHint: string;
  uploadDropActive: string;
  clearPhoto: string;
  presetLabel: string;
  presetAvatar: string;
  presetIcon: string;
  presetScene: string;
  gridLabel: string;
  avatarGrid32: string;
  avatarGrid48: string;
  avatarGrid64: string;
  paletteLabel: string;
  adaptiveLabel: string;
  adaptiveShort: string;
  paletteDisabledScene: string;
  paletteLockedIcon: string;
  paletteRestrictedTag: string;
  paletteDisabledTag: string;
  paletteRestrictedNote: string;
  maxColorsLabel: string;
  faceCropLabel: string;
  faceCropLocked: string;
  removeBgLabel: string;
  removeBgLockedScene: string;
  selOutLabel: string;
  selOutLockedIcon: string;
  selOutLockedScene: string;
  ditherLabel: string;
  ditherLocked: string;
  scaleLabel: string;
  convertButton: string;
  converting: string;
  needPhotoHint: string;
  stageOriginal: string;
  stageOutput: string;
  stageEmptyTitle: string;
  stageEmptyBody: string;
  stageReadyBody: string;
  stageLoading: string;
  stageInvalidated: string;
  zoomLabel: string;
  matteLabel: string;
  matteCream: string;
  matteMidnight: string;
  mockSampleNotice: string;
  circularPreviewLabel: string;
  badgeToggleLabel: string;
  badgeNone: string;
  badgeParchment: string;
  circularPreviewNote: string;
  telemetryHeading: string;
  zeroMixelPass: string;
  binaryAlphaPass: string;
  colorsLabel: string;
  engineLabel: string;
  engineV1Deterministic: string;
  engineV2Neural: string;
  engineV1Fallback: string;
  engineFallbackNote: string;
  ssimLabel: string;
  latencyLabel: string;
  swatchesLabel: string;
  exportsLabel: string;
  export1x: string;
  exportNx: string;
  exportHex: string;
  exportManifest: string;
  useAvatar: string;
  errorTitle: string;
  retryAction: string;
  openGalleryAction: string;
  galleryHeading: string;
  galleryHint: string;
  galleryEmptyTitle: string;
  galleryEmptyBody: string;
  galleryEmptyAction: string;
  galleryLoading: string;
  gallerySelected: string;
  galleryNoUploadNote: string;
  receiptHeading: string;
  receiptPredefined: string;
  receiptCustom: string;
  receiptBadgePrefix: string;
  receiptIdPrefix: string;
  receiptClear: string;
  fileUnsupported: string;
  fileTooLarge: string;
  fileEmpty: string;
  healthReady: string;
  healthUnavailable: string;
  capYunet: string;
  capCutout: string;
  capV2: string;
  capActive: string;
  capInactive: string;
}

export const COPY: Record<LocaleId, CopyBundle> = {
  en: {
    dir: 'ltr',
    lang: 'en',
    appTitle: 'Pixel16 Studio',
    appSubtitle: '16-bit sprite converter and DuoKhata registration avatar picker.',
    modeMock: 'Mock',
    modeLive: 'Live',
    mockBadge: 'MOCK MODE',
    offlineBanner: 'FastAPI is offline. Live conversion and server gallery are unavailable.',
    retryLive: 'Retry Live',
    switchToMock: 'Switch to Mock Mode',
    tabConvert: 'Convert a photo',
    tabGallery: 'Choose an avatar',
    uploadLabel: 'Source image',
    uploadButton: 'Choose PNG or JPEG',
    uploadHint: 'Still PNG or JPEG up to 10 MiB. Drop here or use the button.',
    uploadDropActive: 'Release to load image',
    clearPhoto: 'Remove',
    presetLabel: 'Preset',
    presetAvatar: 'Avatar',
    presetIcon: 'UI Icon',
    presetScene: 'Scene Banner',
    gridLabel: 'Native grid',
    avatarGrid32: '32×32 (Mini)',
    avatarGrid48: '48×48 (Avatar — Default)',
    avatarGrid64: '64×64 (Detailed Portrait)',
    paletteLabel: 'Palette',
    adaptiveLabel: 'Adaptive Oklab K-Means',
    adaptiveShort: 'Adaptive Oklab',
    paletteDisabledScene: 'Sweetie 16 is disabled for Scene Banner.',
    paletteLockedIcon: 'UI Icon uses DuoKhata-32 only.',
    paletteRestrictedTag: 'rights pending',
    paletteDisabledTag: 'disabled',
    paletteRestrictedNote:
      'Only DuoKhata-32 and Adaptive Oklab K-Means are cleared for registration; reference palettes are disabled pending rights.',
    maxColorsLabel: 'Max colors (K)',
    faceCropLabel: 'Smart face crop',
    faceCropLocked: 'Available on Avatar only.',
    removeBgLabel: 'Background cutout',
    removeBgLockedScene: 'Scene Banner stays opaque.',
    selOutLabel: '1px sel-out outline',
    selOutLockedIcon: 'Required on UI Icon.',
    selOutLockedScene: 'Disabled on Scene Banner.',
    ditherLabel: 'Bayer 4x4 dither',
    ditherLocked: 'Locked to 0% for Avatar and UI Icon.',
    scaleLabel: 'Export scale',
    convertButton: 'Convert to 16-Bit',
    converting: 'Converting...',
    needPhotoHint: 'Choose a PNG or JPEG image before converting.',
    stageOriginal: 'Original',
    stageOutput: 'Crisp pixel output',
    stageEmptyTitle: 'No preview yet',
    stageEmptyBody: 'Upload a PNG or JPEG on the left, then click Convert to 16-Bit.',
    stageReadyBody: 'Settings changed. Click Convert to 16-Bit to render the updated sprite.',
    stageLoading: 'Processing image and verifying pixel invariants...',
    stageInvalidated: 'Previous output cleared after settings or input changed.',
    zoomLabel: 'Integer zoom',
    matteLabel: 'Backdrop',
    matteCream: 'Cream',
    matteMidnight: 'Midnight',
    mockSampleNotice:
      'Mock mode returns frozen contract fixtures. Output reflects the sample manifest rather than modified options.',
    circularPreviewLabel: 'Registration circle preview',
    badgeToggleLabel: 'Badge layer',
    badgeNone: 'None',
    badgeParchment: 'Parchment',
    circularPreviewNote: 'Presentation only. Downloaded PNG remains an unmasked square.',
    telemetryHeading: 'Invariant checks',
    zeroMixelPass: 'Zero-Mixel PASS',
    binaryAlphaPass: 'Binary Alpha PASS',
    colorsLabel: 'Colors',
    engineLabel: 'Engine',
    engineV1Deterministic: 'v1 deterministic',
    engineV2Neural: 'v2 neural',
    engineV1Fallback: 'v1 fallback',
    engineFallbackNote: 'Neural pass missed structural gate; retried with deterministic v1.',
    ssimLabel: 'SSIM',
    latencyLabel: 'Latency',
    swatchesLabel: 'Used swatches',
    exportsLabel: 'Exports',
    export1x: '1x Native PNG',
    exportNx: 'Crisp PNG',
    exportHex: '.hex Palette',
    exportManifest: 'Manifest JSON',
    useAvatar: 'Use as Registration Avatar',
    errorTitle: 'Request failed',
    retryAction: 'Retry',
    openGalleryAction: 'Choose an avatar',
    galleryHeading: 'Predefined pixel avatars',
    galleryHint: 'Select one sprite with mouse or arrow keys. No photo upload required.',
    galleryEmptyTitle: 'No predefined avatars available',
    galleryEmptyBody: 'The catalog returned an empty list. Convert a photo instead.',
    galleryEmptyAction: 'Convert a photo',
    galleryLoading: 'Loading avatar catalog...',
    gallerySelected: 'Selected',
    galleryNoUploadNote: 'Confirms the stable avatar ID directly without calling /api/v1/convert.',
    receiptHeading: 'Registration avatar confirmed',
    receiptPredefined: 'Predefined gallery sprite selected',
    receiptCustom: 'Custom converted sprite selected',
    receiptBadgePrefix: 'Badge layer:',
    receiptIdPrefix: 'Avatar ID:',
    receiptClear: 'Change avatar',
    fileUnsupported: 'Choose a PNG or JPEG file.',
    fileTooLarge: 'Choose an image up to 10 MiB.',
    fileEmpty: 'The selected file is empty.',
    healthReady: 'Live API ready',
    healthUnavailable: 'Offline',
    capYunet: 'YuNet face-crop',
    capCutout: 'Cutout',
    capV2: 'NAFNet v2',
    capActive: 'Active',
    capInactive: 'Inactive',
  },
  'ur-Latn': {
    dir: 'ltr',
    lang: 'ur-Latn',
    appTitle: 'Pixel16 Studio',
    appSubtitle: '16-bit pixel converter aur DuoKhata registration avatar picker.',
    modeMock: 'Mock',
    modeLive: 'Live',
    mockBadge: 'MOCK MODE',
    offlineBanner: 'FastAPI offline hai. Live conversion abhi dastiyab nahi.',
    retryLive: 'Dobara Live Check',
    switchToMock: 'Mock Mode par jayen',
    tabConvert: 'Photo convert karein',
    tabGallery: 'Avatar chunein',
    uploadLabel: 'Asal tasveer',
    uploadButton: 'PNG ya JPEG chunein',
    uploadHint: '10 MiB tak PNG ya JPEG file drop karein ya button dabayen.',
    uploadDropActive: 'Image load karne ke liye chhorein',
    clearPhoto: 'Hata dein',
    presetLabel: 'Preset',
    presetAvatar: 'Avatar',
    presetIcon: 'UI Icon',
    presetScene: 'Scene Banner',
    gridLabel: 'Native grid',
    avatarGrid32: '32×32 (Mini)',
    avatarGrid48: '48×48 (Avatar — Default)',
    avatarGrid64: '64×64 (Detailed Portrait)',
    paletteLabel: 'Palette',
    adaptiveLabel: 'Adaptive Oklab K-Means',
    adaptiveShort: 'Adaptive Oklab',
    paletteDisabledScene: 'Scene Banner ke liye Sweetie 16 band hai.',
    paletteLockedIcon: 'UI Icon sirf DuoKhata-32 istemal karta hai.',
    paletteRestrictedTag: 'rights baqi',
    paletteDisabledTag: 'band',
    paletteRestrictedNote:
      'Registration ke liye sirf DuoKhata-32 aur Adaptive Oklab K-Means khule hain; baqi palettes rights pending hone ki wajah se band hain.',
    maxColorsLabel: 'Zyada se zyada rang (K)',
    faceCropLabel: 'Smart face crop',
    faceCropLocked: 'Sirf Avatar par dastiyab hai.',
    removeBgLabel: 'Background cutout',
    removeBgLockedScene: 'Scene Banner opaque rehta hai.',
    selOutLabel: '1px sel-out outline',
    selOutLockedIcon: 'UI Icon par lazmi hai.',
    selOutLockedScene: 'Scene Banner par band hai.',
    ditherLabel: 'Bayer 4x4 dither',
    ditherLocked: 'Avatar aur UI Icon par 0% par lock hai.',
    scaleLabel: 'Export scale',
    convertButton: '16-Bit banayen',
    converting: 'Ban raha hai...',
    needPhotoHint: 'Convert karne se pehle PNG ya JPEG file chunein.',
    stageOriginal: 'Asal',
    stageOutput: 'Saaf pixel output',
    stageEmptyTitle: 'Abhi koi preview nahi',
    stageEmptyBody: 'PNG ya JPEG file chunein aur 16-Bit banayen dabayen.',
    stageReadyBody: 'Settings badal gayi hain. Naya sprite dekhne ke liye dobara convert karein.',
    stageLoading: 'Tasveer convert aur verify ho rahi hai...',
    stageInvalidated: 'Settings badalne par pichla output saaf kar diya gaya.',
    zoomLabel: 'Integer zoom',
    matteLabel: 'Backdrop',
    matteCream: 'Cream',
    matteMidnight: 'Midnight',
    mockSampleNotice:
      'Mock mode mein frozen contract sample wapas milta hai. Badli hui settings live mode mein apply hongi.',
    circularPreviewLabel: 'Registration circle preview',
    badgeToggleLabel: 'Badge layer',
    badgeNone: 'Koi nahi',
    badgeParchment: 'Parchment',
    circularPreviewNote: 'Sirf preview ke liye. Download PNG chaukoor hi rehta hai.',
    telemetryHeading: 'Invariant checks',
    zeroMixelPass: 'Zero-Mixel PASS',
    binaryAlphaPass: 'Binary Alpha PASS',
    colorsLabel: 'Rang',
    engineLabel: 'Engine',
    engineV1Deterministic: 'v1 deterministic',
    engineV2Neural: 'v2 neural',
    engineV1Fallback: 'v1 fallback',
    engineFallbackNote: 'Neural pass gate se neeche raha; deterministic v1 se dobara banaya gaya.',
    ssimLabel: 'SSIM',
    latencyLabel: 'Latency',
    swatchesLabel: 'Istemal shuda rang',
    exportsLabel: 'Exports',
    export1x: '1x Native PNG',
    exportNx: 'Crisp PNG',
    exportHex: '.hex Palette',
    exportManifest: 'Manifest JSON',
    useAvatar: 'Registration Avatar rakhein',
    errorTitle: 'Request nakam hui',
    retryAction: 'Dobara koshish',
    openGalleryAction: 'Avatar chunein',
    galleryHeading: 'Taiyar pixel avatars',
    galleryHint: 'Mouse ya arrow keys se aik sprite chunein. Upload zaroori nahi.',
    galleryEmptyTitle: 'Koi taiyar avatar nahi mila',
    galleryEmptyBody: 'Catalog khali hai. Iske bajaye photo convert karein.',
    galleryEmptyAction: 'Photo convert karein',
    galleryLoading: 'Avatar catalog load ho raha hai...',
    gallerySelected: 'Muntakhib',
    galleryNoUploadNote: 'Bina /api/v1/convert call kiye seedha avatar ID confirm hota hai.',
    receiptHeading: 'Registration avatar tay ho gaya',
    receiptPredefined: 'Gallery se avatar chuna gaya',
    receiptCustom: 'Convert shuda sprite chuna gaya',
    receiptBadgePrefix: 'Badge layer:',
    receiptIdPrefix: 'Avatar ID:',
    receiptClear: 'Avatar badlein',
    fileUnsupported: 'Sirf PNG ya JPEG file chunein.',
    fileTooLarge: '10 MiB se chhoti tasveer chunein.',
    fileEmpty: 'Muntakhib file khali hai.',
    healthReady: 'Live API tayar hai',
    healthUnavailable: 'Offline',
    capYunet: 'YuNet face-crop',
    capCutout: 'Cutout',
    capV2: 'NAFNet v2',
    capActive: 'Active',
    capInactive: 'Inactive',
  },
  ur: {
    dir: 'rtl',
    lang: 'ur',
    appTitle: 'Pixel16 Studio',
    appSubtitle: '16-بٹ پکسل کنورٹر اور دو کھاتہ رجسٹریشن اوتار کا انتخاب۔',
    modeMock: 'Mock',
    modeLive: 'Live',
    mockBadge: 'MOCK MODE',
    offlineBanner: 'FastAPI بند ہے۔ لائیو کنورژن ابھی دستیاب نہیں ہے۔',
    retryLive: 'دوبارہ چیک کریں',
    switchToMock: 'Mock Mode پر جائیں',
    tabConvert: 'تصویر تبدیل کریں',
    tabGallery: 'اوتار منتخب کریں',
    uploadLabel: 'اصل تصویر',
    uploadButton: 'PNG یا JPEG منتخب کریں',
    uploadHint: '10 MiB تک PNG یا JPEG فائل یہاں رکھیں یا بٹن دبائیں۔',
    uploadDropActive: 'تصویر لوڈ کرنے کے لیے چھوڑ دیں',
    clearPhoto: 'ہٹائیں',
    presetLabel: 'پری سیٹ',
    presetAvatar: 'اوتار',
    presetIcon: 'آئیکن',
    presetScene: 'بینر',
    gridLabel: 'نیٹو گرڈ',
    avatarGrid32: '32×32 (چھوٹا)',
    avatarGrid48: '48×48 (اوتار — بنیادی)',
    avatarGrid64: '64×64 (تفصیلی پورٹریٹ)',
    paletteLabel: 'پیلیٹ',
    adaptiveLabel: 'Adaptive Oklab K-Means',
    adaptiveShort: 'Adaptive Oklab',
    paletteDisabledScene: 'بینر کے لیے Sweetie 16 بند ہے۔',
    paletteLockedIcon: 'آئیکن صرف DuoKhata-32 استعمال کرتا ہے۔',
    paletteRestrictedTag: 'حقوق زیر التواء',
    paletteDisabledTag: 'بند',
    paletteRestrictedNote:
      'رجسٹریشن کے لیے صرف DuoKhata-32 اور Adaptive Oklab K-Means دستیاب ہیں؛ حوالہ جاتی پیلیٹس حقوق زیر التواء ہونے کی وجہ سے بند ہیں۔',
    maxColorsLabel: 'زیادہ سے زیادہ رنگ (K)',
    faceCropLabel: 'چہرے کا سمارٹ کراپ',
    faceCropLocked: 'صرف اوتار کے لیے دستیاب ہے۔',
    removeBgLabel: 'پس منظر ہٹائیں',
    removeBgLockedScene: 'بینر کا پس منظر برقرار رہتا ہے۔',
    selOutLabel: '1px سل آؤٹ لائن',
    selOutLockedIcon: 'آئیکن پر لازمی ہے۔',
    selOutLockedScene: 'بینر پر بند ہے۔',
    ditherLabel: 'Bayer 4x4 ڈیدر',
    ditherLocked: 'اوتار اور آئیکن پر 0% پر مقفل ہے۔',
    scaleLabel: 'ایکسپورٹ اسکیل',
    convertButton: '16-بٹ میں تبدیل کریں',
    converting: 'تبدیل ہو رہا ہے...',
    needPhotoHint: 'تبدیلی سے پہلے PNG یا JPEG تصویر منتخب کریں۔',
    stageOriginal: 'اصل',
    stageOutput: 'صاف پکسل نتیجہ',
    stageEmptyTitle: 'ابھی کوئی پیش نظارہ نہیں',
    stageEmptyBody: 'تصویر منتخب کریں اور 16-بٹ میں تبدیل کریں دبائیں۔',
    stageReadyBody: 'ترتیبات تبدیل ہو گئی ہیں۔ نیا نتیجہ دیکھنے کے لیے دوبارہ تبدیل کریں۔',
    stageLoading: 'تصویر پروسیس اور تصدیق ہو رہی ہے...',
    stageInvalidated: 'ترتیبات بدلنے پر پچھلا نتیجہ ہٹا دیا گیا ہے۔',
    zoomLabel: 'زوم',
    matteLabel: 'پس منظر',
    matteCream: 'کریم',
    matteMidnight: 'گہرا نیلا',
    mockSampleNotice:
      'Mock Mode میں مقررہ نمونہ واپس آتا ہے۔ تبدیل شدہ ترتیبات لائیو موڈ میں لاگو ہوں گی۔',
    circularPreviewLabel: 'رجسٹریشن دائرہ پیش نظارہ',
    badgeToggleLabel: 'بیج تہہ',
    badgeNone: 'کوئی نہیں',
    badgeParchment: 'پارچمنٹ',
    circularPreviewNote: 'صرف پیش نظارے کے لیے۔ ڈاؤن لوڈ PNG چوکور رہتا ہے۔',
    telemetryHeading: 'تکنیکی تصدیق',
    zeroMixelPass: 'Zero-Mixel PASS',
    binaryAlphaPass: 'Binary Alpha PASS',
    colorsLabel: 'رنگ',
    engineLabel: 'انجن',
    engineV1Deterministic: 'v1 deterministic',
    engineV2Neural: 'v2 neural',
    engineV1Fallback: 'v1 fallback',
    engineFallbackNote: 'نیورل نتیجہ معیار کے دروازے سے کم رہا؛ v1 سے دوبارہ تیار کیا گیا۔',
    ssimLabel: 'SSIM',
    latencyLabel: 'وقت',
    swatchesLabel: 'استعمال شدہ رنگ',
    exportsLabel: 'ڈاؤن لوڈ',
    export1x: '1x Native PNG',
    exportNx: 'Crisp PNG',
    exportHex: '.hex Palette',
    exportManifest: 'Manifest JSON',
    useAvatar: 'رجسٹریشن اوتار کے طور پر رکھیں',
    errorTitle: 'درخواست ناکام رہی',
    retryAction: 'دوبارہ کوشش کریں',
    openGalleryAction: 'اوتار منتخب کریں',
    galleryHeading: 'تیار پکسل اوتار',
    galleryHint: 'ماؤس یا تیر کے بٹن سے ایک اوتار منتخب کریں۔',
    galleryEmptyTitle: 'کوئی تیار اوتار موجود نہیں',
    galleryEmptyBody: 'فہرست خالی ہے۔ اس کے بجائے تصویر تبدیل کریں۔',
    galleryEmptyAction: 'تصویر تبدیل کریں',
    galleryLoading: 'اوتار فہرست لوڈ ہو رہی ہے...',
    gallerySelected: 'منتخب شدہ',
    galleryNoUploadNote: 'یہ انتخاب /api/v1/convert کال کیے بغیر اوتار آئی ڈی کی تصدیق کرتا ہے۔',
    receiptHeading: 'رجسٹریشن اوتار کی تصدیق ہو گئی',
    receiptPredefined: 'گیلری سے اوتار منتخب کیا گیا',
    receiptCustom: 'تبدیل شدہ تصویر منتخب کی گئی',
    receiptBadgePrefix: 'بیج تہہ:',
    receiptIdPrefix: 'اوتار آئی ڈی:',
    receiptClear: 'اوتار تبدیل کریں',
    fileUnsupported: 'صرف PNG یا JPEG فائل منتخب کریں۔',
    fileTooLarge: '10 MiB سے چھوٹی تصویر منتخب کریں۔',
    fileEmpty: 'منتخب فائل خالی ہے۔',
    healthReady: 'لائیو API تیار ہے',
    healthUnavailable: 'بند',
    capYunet: 'YuNet face-crop',
    capCutout: 'Cutout',
    capV2: 'NAFNet v2',
    capActive: 'Active',
    capInactive: 'Inactive',
  },
};
