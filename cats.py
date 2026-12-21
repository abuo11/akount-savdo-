def c(name, photos, fields):
    return {"name": name, "photos": photos.split(","), "fields": fields.split(",")}

CATS = {
 "dls": c("DLS", "Asosiy tarkib,Zaxira,Level,Oltin medallar,Tier darajasi,To‘liq tarkib,Classic o‘yinchilar",
          "O‘yinchilar soni,Classic o‘yinchilar,Full o‘yinchilar,Ulangan (Google/Apple),Full bo‘lmaganlar,Tanga va olmos,Tier,Noyob futbolchilar"),
 "instagram": c("Instagram", "Profil,Obunachilar statistikasi,30 kunlik qamrov,Istoriya ko‘rishlari,Reels ko‘rishlari,Layk va izohlar,Akkaunt holati",
          "Obunachilar,Obunalar,Postlar,Istoriya ko‘rishi,30 kunlik qamrov,Yo‘nalish,Ochilgan yil,Cheklov"),
 "freefire": c("Free Fire", "Profil,Personajlar,Kostyumlar,Qurol skinlari,Emotsiyalar,Rank,Mashina va petlar",
          "Level,Rank,Personajlar,Skinlar,Evo qurollar,Olmos,Ulangan akkaunt,Noyob buyumlar"),
 "pubg": c("PUBG", "Profil,Kostyumlar,X-suit,Qurol skinlari,Mashinalar,Rank,Royale Pass",
          "Level,Rank,K/D,Mifik buyumlar,Upgrade qurollar,UC,Ulangan akkaunt"),
 "fcmobile": c("FC Mobile", "Asosiy tarkib,Zaxira,Barcha o‘yinchilar,OVR,Rank,Tanga va gemlar,Noyob o‘yinchilar",
          "OVR,O‘yinchilar soni,Top futbolchilar,Tanga va gem,Rank,Ulangan akkaunt"),
 "pes": c("PES", "Asosiy tarkib,Zaxira,Epic kartalar,Big Time va Show Time,Divizion,Coin va GP,Barcha o‘yinchilar",
          "Jamoa kuchi,Epic va Legend soni,Coin,GP,Divizion,Konami ID"),
}
