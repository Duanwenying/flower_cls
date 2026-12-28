"""常见花卉的扩展资料，可按需继续补充。"""


DEFAULT_DETAILS = {
    "scientific_name": "",
    "growth_status": "暂无该花种的详细生长状态资料。",
    "growth_habits": "暂无该花种的详细生长习性资料。",
}


FLOWER_DETAILS = {
    "lotus": {
        "scientific_name": "Nelumbo nucifera",
        "growth_status": (
            "多年生水生草本，根状茎（藕）横生，叶盾状圆形，挺出水面，"
            "花期6-9月，花单生，大而艳丽，花色粉、白等"
        ),
        "growth_habits": (
            "喜阳光充足、温暖的环境，耐寒性中等，适宜静水栽培，"
            "水深50-100cm，忌浑浊水和荫蔽"
        ),
        "care": {
            "light": "喜充足阳光，避免长期荫蔽。",
            "watering": "保持静水或浅水环境，水深约50-100cm，忌浑浊水。",
            "temperature": "喜温暖，耐寒性中等，越冬时注意防冻。",
            "fertilizing": "生长期可少量补充水生植物肥，避免过量。",
            "pest_control": "留意蚜虫和叶斑，保持水质清洁并加强通风。",
        },
    },
    "rose": {
        "scientific_name": "Rosa rugosa",
        "growth_status": "落叶灌木，茎常具皮刺，羽状复叶，花单生或簇生，花色丰富。",
        "growth_habits": "喜阳光充足、通风良好，耐寒，宜疏松肥沃且排水良好的土壤。",
        "care": {
            "light": "喜充足阳光和良好通风。",
            "watering": "见干见湿，避免盆土长期积水。",
            "temperature": "耐寒性较强，夏季高温时适当遮阴通风。",
            "fertilizing": "生长期薄肥勤施，花期前可补充磷钾肥。",
            "pest_control": "常见蚜虫、红蜘蛛，定期检查叶背并保持通风。",
        },
    },
    "sunflower": {
        "scientific_name": "Helianthus annuus",
        "growth_status": "一年生草本，茎直立，头状花序大而明显，花期夏季至秋季。",
        "growth_habits": "喜充足阳光，耐旱，宜排水良好的土壤。",
        "care": {
            "light": "喜充足直射光。",
            "watering": "生长期保持土壤湿润，开花后避免积水，较耐旱。",
            "temperature": "喜温暖，幼苗期注意防低温。",
            "fertilizing": "前期少施氮肥，现蕾和花期适量补充磷钾肥。",
            "pest_control": "注意蚜虫、螟虫和菌核病，避免种植过密。",
        },
    },
    "primula": {
        "scientific_name": "Primula spp.",
        "growth_status": "多为多年生草本，基生叶，花色丰富，多在早春开花。",
        "growth_habits": "喜凉爽、湿润和半阴环境，忌高温强光。",
        "care": {
            "light": "喜明亮散射光或半阴，避免强光直晒。",
            "watering": "保持土壤湿润但不积水。",
            "temperature": "喜凉爽，忌高温，夏季注意降温和通风。",
            "fertilizing": "生长期薄肥勤施，花期减少浓肥。",
            "pest_control": "注意灰霉病和蚜虫，避免叶面积水并加强通风。",
        },
    },
    "daffodil": {
        "scientific_name": "Narcissus pseudonarcissus",
        "growth_status": "多年生球根草本，花被片和副花冠形成喇叭状花朵。",
        "growth_habits": "喜冷凉湿润、阳光充足，要求排水良好的土壤。",
    },
    "carnation": {
        "scientific_name": "Dianthus caryophyllus",
        "growth_status": "多年生草本，叶线形，花芳香，花瓣边缘常有锯齿。",
        "growth_habits": "喜充足阳光和通风环境，较耐旱，忌积水。",
    },
    "hibiscus": {
        "scientific_name": "Hibiscus rosa-sinensis",
        "growth_status": "常绿灌木，叶互生，花大而艳丽，常见红、粉等色。",
        "growth_habits": "喜温暖湿润和充足光照，不耐严寒。",
    },
    "camellia": {
        "scientific_name": "Camellia japonica",
        "growth_status": "常绿灌木或小乔木，叶革质，花大，冬春开花。",
        "growth_habits": "喜半阴、湿润和酸性土壤，忌强光和积水。",
    },
    "magnolia": {
        "scientific_name": "Magnolia denudata",
        "growth_status": "落叶乔木，花大，常先叶开放，花色白或淡紫。",
        "growth_habits": "喜阳光充足，较耐寒，宜肥沃排水良好的土壤。",
    },
    "water lily": {
        "scientific_name": "Nymphaea spp.",
        "growth_status": "多年生水生草本，叶浮于水面，花多昼开夜合。",
        "growth_habits": "喜阳光充足和静水环境，水深依品种而定。",
    },
    "morning glory": {
        "scientific_name": "Ipomoea nil",
        "growth_status": "一年生缠绕草本，花冠漏斗状，多在清晨开放。",
        "growth_habits": "喜温暖、阳光充足，宜肥沃排水良好的土壤。",
    },
    "passion flower": {
        "scientific_name": "Passiflora caerulea",
        "growth_status": "多年生攀援藤本，花形奇特，副花冠呈丝状。",
        "growth_habits": "喜温暖和充足阳光，需支架攀援。",
    },
    "foxglove": {
        "scientific_name": "Digitalis purpurea",
        "growth_status": "二年生或多年生草本，花序高大，花冠钟状。",
        "growth_habits": "喜半阴、湿润和排水良好的土壤。",
    },
    "poinsettia": {
        "scientific_name": "Euphorbia pulcherrima",
        "growth_status": "常绿灌木，顶端苞片艳丽，常作节日观赏植物。",
        "growth_habits": "喜温暖和充足光照，短日照条件下易形成彩色苞片。",
    },
    "anthurium": {
        "scientific_name": "Anthurium andraeanum",
        "growth_status": "多年生草本，佛焰苞鲜亮，肉穗花序明显。",
        "growth_habits": "喜温暖、高湿和散射光，忌强光直射。",
    },
    "azalea": {
        "scientific_name": "Rhododendron simsii",
        "growth_status": "常绿或半常绿灌木，花冠漏斗状，花色丰富。",
        "growth_habits": "喜酸性土壤、半阴和湿润环境。",
    },
    "geranium": {
        "scientific_name": "Geranium spp.",
        "growth_status": "多年生草本，叶掌状分裂，花小而繁密。",
        "growth_habits": "喜阳光充足和冷凉环境，耐寒性较好。",
    },
    "pelargonium": {
        "scientific_name": "Pelargonium hortorum",
        "growth_status": "多年生草本或亚灌木，叶常具香气，花色丰富。",
        "growth_habits": "喜充足光照和温暖干燥环境，忌积水。",
    },
    "marigold": {
        "scientific_name": "Tagetes erecta",
        "growth_status": "一年生草本，头状花序，花色以黄、橙为主。",
        "growth_habits": "喜阳光充足和温暖环境，适应性强。",
    },
    "english marigold": {
        "scientific_name": "Calendula officinalis",
        "growth_status": "一年生或二年生草本，舌状花金黄色，常用于花坛和药用。",
        "growth_habits": "喜冷凉和充足阳光，耐寒性较好。",
    },
    "common dandelion": {
        "scientific_name": "Taraxacum officinale",
        "growth_status": "多年生草本，叶基生，头状花序黄色，冠毛随种子传播。",
        "growth_habits": "耐寒、耐旱，适应性强。",
    },
    "oxeye daisy": {
        "scientific_name": "Leucanthemum vulgare",
        "growth_status": "多年生草本，头状花序，白色舌状花和黄色管状花。",
        "growth_habits": "喜阳光充足和排水良好的土壤。",
    },
    "purple coneflower": {
        "scientific_name": "Echinacea purpurea",
        "growth_status": "多年生草本，头状花序，中心隆起，舌状花紫红色。",
        "growth_habits": "喜阳光和排水良好的土壤，耐旱。",
    },
    "tiger lily": {
        "scientific_name": "Lilium lancifolium",
        "growth_status": "多年生鳞茎草本，花被片反卷，常有深色斑点。",
        "growth_habits": "喜阳光和湿润排水良好的土壤。",
    },
    "moon orchid": {
        "scientific_name": "Phalaenopsis amabilis",
        "growth_status": "附生兰，叶片宽厚，花序弓形，花色多为白或粉。",
        "growth_habits": "喜温暖、高湿和散射光，忌强光直射。",
    },
    "bird of paradise": {
        "scientific_name": "Strelitzia reginae",
        "growth_status": "多年生草本，叶片大型，花序形似鸟头。",
        "growth_habits": "喜充足阳光和温暖环境，不耐寒。",
    },
    "king protea": {
        "scientific_name": "Protea cynaroides",
        "growth_status": "常绿灌木，头状花序大型，苞片粉红至红色。",
        "growth_habits": "喜阳光充足、排水良好的酸性土壤，较耐旱。",
    },
    "sweet pea": {
        "scientific_name": "Lathyrus odoratus",
        "growth_status": "一年生藤本，蝶形花，花色丰富，具有香气。",
        "growth_habits": "喜凉爽、阳光充足，需支架攀援，忌高温。",
    },
    "snapdragon": {
        "scientific_name": "Antirrhinum majus",
        "growth_status": "多年生或一年生草本，穗状花序，花冠唇形。",
        "growth_habits": "喜冷凉和阳光充足，耐寒性较好。",
    },
    "canna lily": {
        "scientific_name": "Canna indica",
        "growth_status": "多年生草本，叶大型，花朵艳丽，常用于园林。",
        "growth_habits": "喜温暖和充足阳光，宜湿润肥沃土壤。",
    },
    "pink primrose": {
        "scientific_name": "Primula rosea",
        "growth_status": "多年生高山草本，植株低矮，基生叶，早春开粉红色花。",
        "growth_habits": "喜凉爽、湿润和充足光照，耐寒，忌高温干旱和积水。",
    },
    "hard-leaved pocket orchid": {
        "scientific_name": "Paphiopedilum micranthum",
        "growth_status": "常绿地生兰，叶硬革质，花单生，粉白色并具兜状唇瓣。",
        "growth_habits": "喜温暖、高湿和散射光，需透气基质，忌强光和积水。",
    },
    "canterbury bells": {
        "scientific_name": "Campanula medium",
        "growth_status": "二年生草本，茎直立，钟形花密集，常见蓝紫、粉和白色。",
        "growth_habits": "喜凉爽和阳光充足，耐半阴，宜排水良好的中性土壤。",
    },
    "monkshood": {
        "scientific_name": "Aconitum napellus",
        "growth_status": "多年生草本，叶掌状分裂，总状花序，花蓝紫色，盔形。",
        "growth_habits": "喜凉爽湿润、半阴或充足光照，耐寒，忌炎热干燥。",
    },
    "globe thistle": {
        "scientific_name": "Echinops spp.",
        "growth_status": "多年生草本，叶缘带刺，头状花序球形，呈蓝紫或灰蓝色。",
        "growth_habits": "喜阳光充足和疏松排水土壤，耐旱，忌积水。",
    },
    "colt's foot": {
        "scientific_name": "Tussilago farfara",
        "growth_status": "多年生草本，早春先花后叶，黄色头状花序，叶片近圆形。",
        "growth_habits": "喜湿润、向阳环境，耐寒，常见于溪边和潮湿土壤。",
    },
    "spear thistle": {
        "scientific_name": "Cirsium vulgare",
        "growth_status": "二年生草本，茎叶具刺，头状花序紫红色，常见于草地。",
        "growth_habits": "喜阳光，适应性强，耐旱，宜排水良好的土壤。",
    },
    "yellow iris": {
        "scientific_name": "Iris pseudacorus",
        "growth_status": "多年生水生草本，叶剑形，黄色花，花期春末至初夏。",
        "growth_habits": "喜阳光和浅水湿润环境，耐寒，适合池边或湿地栽培。",
    },
    "globe-flower": {
        "scientific_name": "Trollius europaeus",
        "growth_status": "多年生草本，花球形，金黄色，叶掌状分裂。",
        "growth_habits": "喜冷凉、湿润和半阴环境，耐寒，忌高温干燥。",
    },
    "peruvian lily": {
        "scientific_name": "Alstroemeria spp.",
        "growth_status": "多年生草本，花漏斗状，花色丰富，常带斑点或条纹。",
        "growth_habits": "喜阳光充足、凉爽湿润，宜肥沃排水良好的土壤。",
    },
    "balloon flower": {
        "scientific_name": "Platycodon grandiflorus",
        "growth_status": "多年生草本，花苞气球状，开放后呈星形，蓝紫或白色。",
        "growth_habits": "喜阳光充足，耐寒，宜疏松排水良好的土壤，忌积水。",
    },
    "giant white arum lily": {
        "scientific_name": "Zantedeschia aethiopica",
        "growth_status": "多年生草本，佛焰苞白色，肉穗花序黄色，叶片箭形。",
        "growth_habits": "喜湿润、半阴和温暖环境，耐寒性有限，忌强光直射。",
    },
    "fire lily": {
        "scientific_name": "Lilium bulbiferum",
        "growth_status": "多年生鳞茎草本，花杯状，橙红至火红色，花期夏季。",
        "growth_habits": "喜阳光充足和排水良好，耐寒，适合凉爽气候。",
    },
    "pincushion flower": {
        "scientific_name": "Scabiosa spp.",
        "growth_status": "多年生或一年生草本，花头圆整似针插，花色蓝紫、粉或白。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐旱，忌闷湿积水。",
    },
    "fritillary": {
        "scientific_name": "Fritillaria meleagris",
        "growth_status": "多年生球根草本，花钟形下垂，花瓣有紫白相间棋盘格纹。",
        "growth_habits": "喜冷凉湿润、半阴环境，宜富含腐殖质的湿润土壤。",
    },
    "red ginger": {
        "scientific_name": "Alpinia purpurata",
        "growth_status": "常绿多年生草本，花序直立，红色苞片鲜艳，真正小花较细小。",
        "growth_habits": "喜温暖、高湿和散射光，需肥沃排水良好的土壤，不耐寒。",
    },
    "grape hyacinth": {
        "scientific_name": "Muscari armeniacum",
        "growth_status": "多年生球根草本，花穗密集，呈蓝紫色小壶状，春初开放。",
        "growth_habits": "喜阳光充足，耐寒，宜排水良好土壤，忌长期积水。",
    },
    "corn poppy": {
        "scientific_name": "Papaver rhoeas",
        "growth_status": "一年生草本，花薄纸质，鲜红常见，也有粉白色品种。",
        "growth_habits": "喜阳光充足，耐旱，宜疏松排水良好的土壤。",
    },
    "prince of wales feathers": {
        "scientific_name": "Celosia argentea var. plumosa",
        "growth_status": "一年生草本，花序羽毛状，颜色鲜红、橙或黄，株形挺拔。",
        "growth_habits": "喜温暖和充足阳光，宜肥沃排水良好的土壤，不耐寒。",
    },
    "stemless gentian": {
        "scientific_name": "Gentiana acaulis",
        "growth_status": "多年生低矮草本，叶密集，花大型，深蓝色，春季开放。",
        "growth_habits": "喜冷凉、阳光充足和湿润排水良好的酸性土壤。",
    },
    "artichoke": {
        "scientific_name": "Cynara cardunculus var. scolymus",
        "growth_status": "多年生草本，叶大型羽裂，头状花序紫色，花蕾可食用。",
        "growth_habits": "喜阳光充足和凉爽气候，需深厚肥沃、排水良好的土壤。",
    },
    "sweet william": {
        "scientific_name": "Dianthus barbatus",
        "growth_status": "多年生或二年生草本，花簇生，瓣缘有齿，花色红、粉、紫或白。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐寒，忌高温积水和闷热。",
    },
    "garden phlox": {
        "scientific_name": "Phlox paniculata",
        "growth_status": "多年生草本，花序大型圆锥状，花色粉、紫、红或白，夏秋开放。",
        "growth_habits": "喜阳光充足或半阴，宜湿润肥沃排水良好的土壤。",
    },
    "love in the mist": {
        "scientific_name": "Nigella damascena",
        "growth_status": "一年生草本，花蓝色或白色，周围有细丝状苞片，蒴果独特。",
        "growth_habits": "喜阳光充足和疏松排水土壤，耐旱，适合凉爽季节栽培。",
    },
    "mexican aster": {
        "scientific_name": "Cosmos bipinnatus",
        "growth_status": "一年生草本，叶细羽状，头状花序，花色粉、白或深红。",
        "growth_habits": "喜阳光充足和温暖环境，耐旱，宜排水良好的土壤。",
    },
    "alpine sea holly": {
        "scientific_name": "Eryngium alpinum",
        "growth_status": "多年生草本，叶带刺，花头蓝紫色，外围苞片银蓝色。",
        "growth_habits": "喜阳光充足，耐寒耐旱，要求排水极好的土壤。",
    },
    "ruby-lipped cattleya": {
        "scientific_name": "Cattleya labiata",
        "growth_status": "附生兰，假鳞茎粗壮，叶厚，花大型，粉紫色，唇瓣深红紫。",
        "growth_habits": "喜温暖、高湿和明亮散射光，需良好通风和透气基质。",
    },
    "cape flower": {
        "scientific_name": "Nerine spp.",
        "growth_status": "多年生球根草本，花葶直立，伞形花序，花粉红或红色，秋季开放。",
        "growth_habits": "喜阳光充足和排水良好环境，耐旱，冬季需相对凉爽。",
    },
    "great masterwort": {
        "scientific_name": "Astrantia major",
        "growth_status": "多年生草本，伞形花序，花瓣状苞片淡粉或白色，中心小花密集。",
        "growth_habits": "喜凉爽、湿润和半阴环境，耐寒，宜富含有机质的土壤。",
    },
    "siam tulip": {
        "scientific_name": "Curcuma alismatifolia",
        "growth_status": "多年生草本，花序高挺，粉紫色苞片醒目，叶披针形。",
        "growth_habits": "喜温暖、湿润和充足光照，忌低温，需排水良好的肥沃土壤。",
    },
    "lenten rose": {
        "scientific_name": "Helleborus orientalis",
        "growth_status": "多年生常绿草本，冬末春初开花，花萼钟状，花色白、粉或紫。",
        "growth_habits": "喜半阴和湿润环境，耐寒，宜富含腐殖质、排水良好的土壤。",
    },
    "barbeton daisy": {
        "scientific_name": "Gerbera jamesonii",
        "growth_status": "多年生草本，基生叶，头状花序大型，花色鲜艳，花期长。",
        "growth_habits": "喜阳光充足和温暖通风，宜疏松肥沃排水良好的土壤。",
    },
    "sword lily": {
        "scientific_name": "Gladiolus spp.",
        "growth_status": "多年生球茎草本，叶剑形，穗状花序，花朵自下而上开放。",
        "growth_habits": "喜阳光充足和温暖环境，宜疏松排水良好的土壤，忌积水。",
    },
    "bolero deep blue": {
        "scientific_name": "Eustoma grandiflorum 'Bolero Deep Blue'",
        "growth_status": "多年生草本常作一年生栽培，花钟状，深蓝紫色，花期长。",
        "growth_habits": "喜阳光充足和温暖通风，宜肥沃排水良好的土壤，忌积水。",
    },
    "wallflower": {
        "scientific_name": "Erysimum cheiri",
        "growth_status": "多年生或二年生草本，花四瓣，常为黄、橙或红褐色，芳香。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐寒，忌积水和闷热。",
    },
    "buttercup": {
        "scientific_name": "Ranunculus spp.",
        "growth_status": "多年生草本，花多为黄色，花瓣有光泽，春末至初夏开放。",
        "growth_habits": "喜阳光和湿润环境，耐寒，宜肥沃保水但不积水的土壤。",
    },
    "petunia": {
        "scientific_name": "Petunia × atkinsiana",
        "growth_status": "多年生草本常作一年生栽培，花漏斗状，花色和花型丰富。",
        "growth_habits": "喜阳光充足和温暖环境，宜疏松肥沃、排水良好的土壤。",
    },
    "wild pansy": {
        "scientific_name": "Viola tricolor",
        "growth_status": "一年生或短命多年生草本，花小，常呈紫、黄、白三色组合。",
        "growth_habits": "喜凉爽和阳光充足，耐寒，宜湿润排水良好的土壤。",
    },
    "bishop of llandaff": {
        "scientific_name": "Dahlia 'Bishop of Llandaff'",
        "growth_status": "多年生球根草本，花鲜红色，叶片深紫近黑，株形直立。",
        "growth_habits": "喜阳光充足和温暖环境，宜肥沃疏松排水良好土壤，忌积水。",
    },
    "gaura": {
        "scientific_name": "Oenothera lindheimeri",
        "growth_status": "多年生草本，花白色或粉红色，花瓣轻盈，花期长。",
        "growth_habits": "喜阳光充足，耐旱，宜排水良好的土壤，忌长期潮湿。",
    },
    "orange dahlia": {
        "scientific_name": "Dahlia spp.",
        "growth_status": "多年生球根草本，头状花序，橙色舌状花层叠，花期夏秋。",
        "growth_habits": "喜阳光充足和温暖环境，需肥沃疏松土壤，忌积水和霜冻。",
    },
    "pink-yellow dahlia": {
        "scientific_name": "Dahlia spp.",
        "growth_status": "多年生球根草本，头状花序，粉黄双色花瓣层叠，观赏性强。",
        "growth_habits": "喜阳光充足和温暖环境，宜肥沃排水良好土壤，忌积水和严寒。",
    },
    "cautleya spicata": {
        "scientific_name": "Cautleya spicata",
        "growth_status": "多年生草本，根茎粗壮，穗状花序，花黄色，苞片带红褐色。",
        "growth_habits": "喜凉爽湿润和半阴环境，需富含有机质且排水良好的土壤。",
    },
    "japanese anemone": {
        "scientific_name": "Anemone hupehensis",
        "growth_status": "多年生草本，花单生或伞形，粉紫或白色，花心黄色，秋初开放。",
        "growth_habits": "喜阳光或半阴和湿润环境，耐寒，宜排水良好的肥沃土壤。",
    },
    "black-eyed susan": {
        "scientific_name": "Rudbeckia hirta",
        "growth_status": "一年生或短命多年生草本，头状花序黄色，中心深褐近黑。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐旱，适应性强。",
    },
    "silverbush": {
        "scientific_name": "Convolvulus cneorum",
        "growth_status": "常绿小灌木，叶银灰色，花漏斗状白色，中心淡黄色。",
        "growth_habits": "喜阳光充足和干燥环境，耐旱，要求排水极好的土壤。",
    },
    "californian poppy": {
        "scientific_name": "Eschscholzia californica",
        "growth_status": "一年生或短命多年生草本，花杯状，橙黄或乳白色，昼开夜合。",
        "growth_habits": "喜阳光充足和干燥环境，耐旱，宜疏松排水良好土壤。",
    },
    "osteospermum": {
        "scientific_name": "Osteospermum spp.",
        "growth_status": "多年生草本或亚灌木，头状花序，花色白、紫、粉或橙，常昼开夜合。",
        "growth_habits": "喜阳光充足和温暖通风，宜排水良好的土壤，忌积水和严寒。",
    },
    "spring crocus": {
        "scientific_name": "Crocus vernus",
        "growth_status": "多年生球茎草本，早春花杯状，紫、白或条纹色，叶线形。",
        "growth_habits": "喜阳光充足和冷凉环境，耐寒，宜排水良好的疏松土壤，夏季休眠。",
    },
    "bearded iris": {
        "scientific_name": "Iris germanica",
        "growth_status": "多年生草本，叶剑形，花大型，外轮花瓣具须毛，花色丰富。",
        "growth_habits": "喜阳光充足和排水极好的土壤，耐旱，忌积水和闷湿。",
    },
    "windflower": {
        "scientific_name": "Anemone coronaria",
        "growth_status": "多年生球根草本，花大而鲜艳，花心深色，花色红、蓝、粉或白。",
        "growth_habits": "喜阳光充足和凉爽气候，宜肥沃疏松排水良好的土壤。",
    },
    "tree poppy": {
        "scientific_name": "Romneya coulteri",
        "growth_status": "落叶或半常绿灌木，叶灰绿色，花大型白色，花心黄色，夏季开放。",
        "growth_habits": "喜阳光充足和干燥环境，耐旱，需排水良好，根系扩展性强。",
    },
    "gazania": {
        "scientific_name": "Gazania rigens",
        "growth_status": "多年生草本常作一年生栽培，头状花序，花色黄、橙或红，昼开夜合。",
        "growth_habits": "喜阳光充足和干燥温暖环境，耐旱，宜排水良好的土壤。",
    },
    "thorn apple": {
        "scientific_name": "Datura stramonium",
        "growth_status": "一年生草本，花漏斗状，白色或紫色，果实带刺，全株有毒。",
        "growth_habits": "喜阳光充足和温暖环境，适应性强，常见于疏松扰动土壤。",
    },
    "toad lily": {
        "scientific_name": "Tricyrtis hirta",
        "growth_status": "多年生草本，叶互生，花星形，白色带紫色斑点，秋季开放。",
        "growth_habits": "喜半阴、湿润和凉爽环境，宜富含腐殖质且排水良好的土壤。",
    },
    "frangipani": {
        "scientific_name": "Plumeria rubra",
        "growth_status": "落叶小乔木，枝粗壮，花五瓣，白、粉或红色，花心黄色，芳香。",
        "growth_habits": "喜阳光充足和温暖环境，耐旱，忌霜冻，宜排水良好土壤。",
    },
    "clematis": {
        "scientific_name": "Clematis spp.",
        "growth_status": "多年生木质或草质藤本，花形多样，花色丰富，多攀援生长。",
        "growth_habits": "喜阳光充足但根部阴凉，宜肥沃湿润排水良好的土壤，需支架。",
    },
    "columbine": {
        "scientific_name": "Aquilegia vulgaris",
        "growth_status": "多年生草本，花下垂，花瓣后方具长距，花色蓝紫、粉或白。",
        "growth_habits": "喜半阴或阳光充足，耐寒，宜湿润富含有机质的排水良好土壤。",
    },
    "desert-rose": {
        "scientific_name": "Adenium obesum",
        "growth_status": "肉质灌木或小乔木，茎干膨大，叶革质，花漏斗状，粉红或红色。",
        "growth_habits": "喜高温、强光和干燥环境，耐旱，忌积水和低温。",
    },
    "tree mallow": {
        "scientific_name": "Malva arborea",
        "growth_status": "二年生或多年生灌木状草本，株高，叶大，花紫色，中心深色。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐旱，耐盐风，忌长期积水。",
    },
    "cyclamen": {
        "scientific_name": "Cyclamen persicum",
        "growth_status": "多年生块茎草本，叶心形带银色斑纹，花反卷，粉、红或白色。",
        "growth_habits": "喜凉爽、湿润和明亮散射光，忌高温强光，需排水良好基质。",
    },
    "watercress": {
        "scientific_name": "Nasturtium officinale",
        "growth_status": "多年生水生或湿生草本，茎匍匐，羽状复叶，小白花，嫩茎可食。",
        "growth_habits": "喜清凉流动浅水和半阴环境，耐寒，忌高温静水。",
    },
    "hippeastrum": {
        "scientific_name": "Hippeastrum spp.",
        "growth_status": "多年生球根草本，叶带状，花大漏斗形，花色红、粉、橙或白。",
        "growth_habits": "喜温暖、阳光充足，宜疏松肥沃排水良好基质，忌积水和低温。",
    },
    "bee balm": {
        "scientific_name": "Monarda didyma",
        "growth_status": "多年生草本，叶芳香，花序顶生，花管状，红或粉紫色。",
        "growth_habits": "喜阳光充足和湿润环境，耐半阴，宜肥沃排水良好的土壤。",
    },
    "ball moss": {
        "scientific_name": "Tillandsia recurvata",
        "growth_status": "小型附生凤梨，叶细线状卷曲，植株呈球团状，常附生于树皮。",
        "growth_habits": "喜温暖、通风和明亮散射光，主要靠叶吸收水汽，忌长期积水。",
    },
    "bougainvillea": {
        "scientific_name": "Bougainvillea spectabilis",
        "growth_status": "常绿攀援灌木，苞片鲜艳，紫红、粉、橙或白色，真正花小。",
        "growth_habits": "喜高温、强光和干燥环境，耐旱，忌积水和霜冻。",
    },
    "mallow": {
        "scientific_name": "Malva sylvestris",
        "growth_status": "二年生或多年生草本，叶掌状分裂，花紫粉色并具深色脉纹。",
        "growth_habits": "喜阳光充足，适应性强，耐旱，宜排水良好土壤。",
    },
    "mexican petunia": {
        "scientific_name": "Ruellia simplex",
        "growth_status": "多年生草本或亚灌木，叶披针形，花漏斗状，紫色或粉色。",
        "growth_habits": "喜温暖、阳光充足和湿润环境，适应性强，忌长期积水和霜冻。",
    },
    "bromelia": {
        "scientific_name": "Bromelia spp.",
        "growth_status": "陆生或附生凤梨科植物，叶莲座状排列，边缘常带刺，中心花序鲜艳。",
        "growth_habits": "喜温暖、高湿和明亮散射光，需透气排水基质，叶杯可储水。",
    },
    "blanket flower": {
        "scientific_name": "Gaillardia pulchella",
        "growth_status": "一年生或多年生草本，头状花序，舌状花红黄相间，花期长。",
        "growth_habits": "喜阳光充足，耐旱耐热，宜疏松排水良好的土壤。",
    },
    "trumpet creeper": {
        "scientific_name": "Campsis radicans",
        "growth_status": "落叶木质藤本，羽状复叶，花喇叭状，橙红或红色，夏季开放。",
        "growth_habits": "喜阳光充足和温暖环境，适应性强，需支架或墙面攀援，耐修剪。",
    },
    "blackberry lily": {
        "scientific_name": "Iris domestica",
        "growth_status": "多年生草本，叶剑形，花橙黄色带红色斑点，果实成熟后似黑莓。",
        "growth_habits": "喜阳光充足和排水良好土壤，耐旱，忌积水和过度荫蔽。",
    },
}


def get_flower_details(english_name):
    """根据英文类别名返回扩展资料，缺失时返回占位说明。"""
    return FLOWER_DETAILS.get(english_name, DEFAULT_DETAILS.copy())


def get_local_care_advice(english_name):
    """返回图鉴中已有的固定养护建议，没有时返回 None。"""
    details = FLOWER_DETAILS.get(english_name, {})
    care = details.get("care")
    return care.copy() if care else None
