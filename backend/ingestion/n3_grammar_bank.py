"""Curated Vietnamese JLPT N3 Grammar Bank.

Each entry strictly adheres to the schema expected by `grammar_points` in
`backend/database/schema.sql` and `docs/api_contract.json`.
"""
from __future__ import annotations

N3_GRAMMAR_PATTERNS: list[dict] = [
    {
        "pattern_ja": "〜において / 〜における",
        "reading_kana": "〜において / 〜における",
        "meaning_vi": "Tại, ở, trong (lĩnh vực, thời điểm, địa điểm - văn phong trang trọng)",
        "formation_rule": "N + において / N + における + N",
        "explanation_vi": "Dạng văn viết trang trọng của trợ từ で, chỉ địa điểm diễn ra sự việc, thời điểm, lĩnh vực hoặc tình huống cụ thể. 「における」 dùng để bổ nghĩa trực tiếp cho danh từ phía sau.",
        "examples": [
            {
                "ja": "来月の会議は東京の本社において行われる。",
                "vi": "Cuộc họp tháng sau sẽ được tổ chức tại trụ sở chính ở Tokyo."
            },
            {
                "ja": "現代社会におけるスマートフォンの役割は大きい。",
                "vi": "Vai trò của điện thoại thông minh trong xã hội hiện đại rất lớn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に対して / 〜に対する",
        "reading_kana": "〜にたいして / 〜にたいする",
        "meaning_vi": "Đối với ~; trái ngược với ~",
        "formation_rule": "N + に対して / N + に対する + N | Thể thông thường + のに対して",
        "explanation_vi": "Dùng với 2 nghĩa chính: (1) hướng thái độ, hành động, cảm xúc về một đối tượng nào đó; (2) nêu sự đối lập, tương phản giữa hai vế (A trái ngược với B).",
        "examples": [
            {
                "ja": "店員はお客さんに対していつも丁寧な言葉を使うべきだ。",
                "vi": "Nhân viên cửa hàng lúc nào cũng nên dùng lời lẽ lịch sự đối với khách hàng."
            },
            {
                "ja": "兄が外向的なのに対して、弟はとても静かな性格だ。",
                "vi": "Trái ngược với anh trai hướng ngoại, em trai có tính cách rất trầm lặng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜について / 〜につき",
        "reading_kana": "〜について / 〜につき",
        "meaning_vi": "Về ~ (chủ đề, nội dung); mỗi ~ / vì ~",
        "formation_rule": "N + について（の + N）",
        "explanation_vi": "Diễn tả đối tượng của hành động suy nghĩ, nói, viết, nghiên cứu ('về vấn đề ~'). Dạng trang trọng hơn là 「につき」.",
        "examples": [
            {
                "ja": "日本の伝統文化についてレポートを書いています。",
                "vi": "Tôi đang viết báo cáo về văn hóa truyền thống Nhật Bản."
            },
            {
                "ja": "新しいプロジェクトについて、みんなで話し合いましょう。",
                "vi": "Hãy cùng nhau thảo luận về dự án mới nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に関して / 〜に関する",
        "reading_kana": "〜にかんして / 〜にかんする",
        "meaning_vi": "Liên quan đến ~, về ~ (trang trọng hơn について)",
        "formation_rule": "N + に関して / N + に関する + N",
        "explanation_vi": "Mang sắc thái trang trọng, phạm vi rộng hơn 「について」, thường dùng trong tin tức, thông báo, văn bản hành chính hoặc học thuật.",
        "examples": [
            {
                "ja": "その事件に関して、警察が詳しく調べている。",
                "vi": "Cảnh sát đang điều tra chi tiết liên quan đến vụ việc đó."
            },
            {
                "ja": "入学試験に関するお知らせがホームページに載っている。",
                "vi": "Thông báo liên quan đến kỳ thi tuyển sinh được đăng trên trang chủ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜によって / 〜による",
        "reading_kana": "〜によって / 〜による",
        "meaning_vi": "Bởi, do, bằng phương tiện ~; tùy theo ~",
        "formation_rule": "N + によって / N + による + N",
        "explanation_vi": "Có 4 cách dùng trọng tâm ở N3: (1) tác nhân trong câu bị động ('bởi ~'); (2) nguyên nhân ('do ~'); (3) phương thức/công cụ ('bằng cách ~'); (4) sự khác biệt tùy thuộc ('tùy vào ~').",
        "examples": [
            {
                "ja": "この小説は有名な作家によって書かれた。",
                "vi": "Cuốn tiểu thuyết này được viết bởi một nhà văn nổi tiếng."
            },
            {
                "ja": "習慣やマナーは国によって大きく異なる。",
                "vi": "Tập quán và phép lịch sự khác nhau rất nhiều tùy theo từng quốc gia."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にとって",
        "reading_kana": "〜にとって",
        "meaning_vi": "Đối với ~ (đứng từ lập trường/góc độ của ai đó)",
        "formation_rule": "N (người/tổ chức) + にとって（は・も・の + N）",
        "explanation_vi": "Đánh giá một sự vật, sự việc từ lập trường hoặc góc nhìn của danh từ đứng trước. Khác với 「に対して」 (hướng hành động tới đối tượng).",
        "examples": [
            {
                "ja": "留学生にとって、漢字を覚えるのは大変なことだ。",
                "vi": "Đối với du học sinh, việc nhớ chữ Hán là điều vất vả."
            },
            {
                "ja": "この写真は私にとって一生の宝物です。",
                "vi": "Tấm ảnh này đối với tôi là báu vật cả đời."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を通じて / 〜を通して",
        "reading_kana": "〜をつうじて / 〜をとおして",
        "meaning_vi": "Thông qua ~; suốt cả khoảng thời gian ~",
        "formation_rule": "N + を通じて / を通して",
        "explanation_vi": "Chỉ phương tiện/trung gian ('thông qua ai/cái gì'), hoặc chỉ sự việc kéo dài xuyên suốt một khoảng thời gian (ví dụ: 「一年を通じて」 suốt cả năm).",
        "examples": [
            {
                "ja": "ボランティア活動を通して、たくさんの友達ができた。",
                "vi": "Thông qua hoạt động tình nguyện, tôi đã kết thêm được nhiều bạn."
            },
            {
                "ja": "この地域は一年を通じて温暖な気候だ。",
                "vi": "Khu vực này có khí hậu ôn hòa suốt cả năm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に基づいて / 〜に基づく",
        "reading_kana": "〜にもとづいて / 〜にもとづく",
        "meaning_vi": "Dựa trên ~, căn cứ vào ~",
        "formation_rule": "N + に基づいて / N + に基づく + N",
        "explanation_vi": "Chỉ sự việc được thực hiện, đánh giá hoặc xây dựng dựa trên cơ sở dữ liệu, sự thật, quy định hoặc kinh nghiệm.",
        "examples": [
            {
                "ja": "この映画は実際に起きた事件に基づいて作られた。",
                "vi": "Bộ phim này được làm dựa trên một vụ việc có thật."
            },
            {
                "ja": "調査の結果に基づく正確な報告が求められている。",
                "vi": "Đang cần báo cáo chính xác dựa trên kết quả khảo sát."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜をもとに（して）",
        "reading_kana": "〜をもとに（して）",
        "meaning_vi": "Lấy ~ làm nền tảng, dựa vào ~ làm chất liệu/căn cứ",
        "formation_rule": "N + をもとに（して）",
        "explanation_vi": "Chỉ nguyên liệu tinh thần, ý tưởng hoặc dữ liệu gốc được dùng để sáng tạo hoặc xây dựng cái mới.",
        "examples": [
            {
                "ja": "祖父の日記をもとにして小説を書いた。",
                "vi": "Tôi đã viết tiểu thuyết dựa trên cuốn nhật ký của ông nội."
            },
            {
                "ja": "アンケート結果をもとに新しい商品を開発する。",
                "vi": "Phát triển sản phẩm mới dựa trên kết quả bảng khảo sát."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にかけて（は）",
        "reading_kana": "〜にかけて（は）",
        "meaning_vi": "Từ ~ đến ~ (thời gian/không gian); về mặt ~ thì (giỏi nhất)",
        "formation_rule": "N1 + から + N2 + にかけて | N (lĩnh vực) + にかけては",
        "explanation_vi": "Dùng để nối khoảng thời gian/địa điểm ước chừng từ A đến B, hoặc dùng với 「〜にかけては」 để khen ngợi sở trường vượt trội ở một lĩnh vực.",
        "examples": [
            {
                "ja": "今夜から明日の朝にかけて、強い雨が降るでしょう。",
                "vi": "Từ tối nay đến sáng mai có lẽ sẽ có mưa lớn."
            },
            {
                "ja": "料理の腕にかけては、母にかなう人はいない。",
                "vi": "Về tay nghề nấu ăn thì không ai sánh bằng mẹ tôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にわたって / 〜にわたる",
        "reading_kana": "〜にわたって / 〜にわたる",
        "meaning_vi": "Trải dài, kéo dài suốt ~ (thời gian, không gian, phạm vi)",
        "formation_rule": "N + にわたって / N + にわたる + N",
        "explanation_vi": "Nhấn mạnh quy mô rộng lớn hoặc thời gian kéo dài của một sự kiện/trạng thái xuyên suốt toàn bộ phạm vi được nêu.",
        "examples": [
            {
                "ja": "その橋の工事は3年間にわたって行われた。",
                "vi": "Công trình cây cầu đó đã được tiến hành suốt 3 năm trời."
            },
            {
                "ja": "会議では幅広い分野にわたる議論が交わされた。",
                "vi": "Tại cuộc họp đã diễn ra những thảo luận trải rộng trên nhiều lĩnh vực."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜をめぐって / 〜をめぐる",
        "reading_kana": "〜をめぐって / 〜をめぐる",
        "meaning_vi": "Xoay quanh vấn đề ~ (tranh luận, đối lập)",
        "formation_rule": "N + をめぐって / N + をめぐる + N",
        "explanation_vi": "Thường đi với các động từ tranh luận, xung đột, cạnh tranh (争う, 議論する, 対立する) xoay quanh một vấn đề trọng tâm.",
        "examples": [
            {
                "ja": "新しいビルの建設をめぐって、住民と会社が話し合っている。",
                "vi": "Người dân và công ty đang thảo luận xoay quanh việc xây dựng tòa nhà mới."
            },
            {
                "ja": "遺産をめぐる争いがテレビのドラマになった。",
                "vi": "Cuộc tranh chấp xoay quanh tài sản thừa kế đã được dựng thành phim truyền hình."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜として",
        "reading_kana": "〜として",
        "meaning_vi": "Với tư cách là ~, như là ~",
        "formation_rule": "N + として（は・も・の + N）",
        "explanation_vi": "Chỉ vai trò, tư cách, chức năng hoặc lập trường của người hay sự vật.",
        "examples": [
            {
                "ja": "彼は来月、通訳として日本へ出張する。",
                "vi": "Tháng sau anh ấy sẽ đi công tác Nhật với tư cách là phiên dịch viên."
            },
            {
                "ja": "この町は温泉の観光地として全国に知られている。",
                "vi": "Thị trấn này được biết đến trên toàn quốc như một điểm du lịch suối nước nóng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にあたって / 〜にあたり",
        "reading_kana": "〜にあたって / 〜にあたり",
        "meaning_vi": "Nhân dịp ~, trước khi bắt đầu ~ (dịp đặc biệt, trang trọng)",
        "formation_rule": "Vる / N + にあたって",
        "explanation_vi": "Dùng khi chuẩn bị bước vào một sự kiện trọng đại, một giai đoạn mới (tốt nghiệp, khai trương, bắt đầu dự án). Mang sắc thái trang trọng.",
        "examples": [
            {
                "ja": "新しい店を開くにあたって、多くの人に助けてもらった。",
                "vi": "Nhân dịp mở cửa hàng mới, tôi đã nhận được sự giúp đỡ của rất nhiều người."
            },
            {
                "ja": "卒業にあたり、お世話になった先生方にお礼を申し上げたい。",
                "vi": "Nhân dịp tốt nghiệp, tôi xin gửi lời cảm ơn đến các thầy cô đã giúp đỡ mình."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にしたがって",
        "reading_kana": "〜にしたがって",
        "meaning_vi": "Theo như ~ (chỉ dẫn, quy tắc); càng ~ càng ~ (biến đổi song hành)",
        "formation_rule": "Vる / N + にしたがって",
        "explanation_vi": "Có 2 nghĩa: (1) tuân theo chỉ thị, quy tắc, lời khuyên; (2) cùng với sự thay đổi của vế 1 thì vế 2 cũng thay đổi theo tỷ lệ thuận.",
        "examples": [
            {
                "ja": "説明書にしたがって、機械を組み立ててください。",
                "vi": "Hãy lắp ráp máy móc theo đúng sách hướng dẫn."
            },
            {
                "ja": "試験の日が近づくにしたがって、緊張が高まってきた。",
                "vi": "Càng đến gần ngày thi, sự căng thẳng càng tăng lên."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜につれて",
        "reading_kana": "〜につれて",
        "meaning_vi": "Cùng với sự thay đổi của ~ thì ~ (tự nhiên biến đổi theo)",
        "formation_rule": "Vる / N (mang tính biến đổi) + につれて",
        "explanation_vi": "Diễn tả sự biến đổi một chiều tự nhiên ở vế 2 kéo theo sau sự biến đổi của vế 1. Không dùng cho ý chí hay mệnh lệnh.",
        "examples": [
            {
                "ja": "年齢を重ねるにつれて、健康の大切さがわかってきた。",
                "vi": "Càng lớn tuổi, tôi càng hiểu được tầm quan trọng của sức khỏe."
            },
            {
                "ja": "経済の発展につれて、人々の生活も豊かになった。",
                "vi": "Cùng với sự phát triển kinh tế, đời sống người dân cũng trở nên sung túc hơn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とともに",
        "reading_kana": "〜とともに",
        "meaning_vi": "Cùng với ~ (người/sự biến đổi); đồng thời ~",
        "formation_rule": "N + とともに | Vる / Aい / Aな・N + である + とともに",
        "explanation_vi": "Có 3 cách dùng: (1) làm cùng ai đó (trang trọng của と一緒に); (2) biến đổi song hành ('cùng với ~'); (3) đồng thời mang hai tính chất/trạng thái.",
        "examples": [
            {
                "ja": "家族とともに楽しいお正月を過ごした。",
                "vi": "Tôi đã trải qua dịp Tết vui vẻ cùng với gia đình."
            },
            {
                "ja": "彼は優秀な研究者であるとともに、よき父親でもある。",
                "vi": "Anh ấy vừa là một nhà nghiên cứu xuất sắc, đồng thời cũng là một người cha tốt."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にともなって",
        "reading_kana": "〜にともなって",
        "meaning_vi": "Đi kèm với ~, kéo theo ~ (biến đổi quy mô xã hội/tự nhiên)",
        "formation_rule": "Vる / N + にともなって（・にともなう + N）",
        "explanation_vi": "Diễn tả khi A thay đổi hoặc xảy ra thì kéo theo hệ quả/sự thay đổi B đi kèm. Thường dùng trong tin tức, văn viết.",
        "examples": [
            {
                "ja": "人口の増加にともなって、住宅不足が深刻になっている。",
                "vi": "Cùng với sự gia tăng dân số, tình trạng thiếu nhà ở đang trở nên nghiêm trọng."
            },
            {
                "ja": "台風の接近にともなう大雨に注意してください。",
                "vi": "Hãy chú ý mưa lớn đi kèm với việc bão đang tiến gần."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を込めて",
        "reading_kana": "〜をこめて",
        "meaning_vi": "Chứa đựng, dồn hết ~ (tình cảm, tấm lòng)",
        "formation_rule": "N (tình cảm/tâm huyết) + を込めて",
        "explanation_vi": "Chỉ hành động được thực hiện với tất cả tình cảm, lòng biết ơn, lời cầu chúc gửi gắm bên trong.",
        "examples": [
            {
                "ja": "母への感謝を込めて、手作りのマフラーをプレゼントした。",
                "vi": "Gửi gắm lòng biết ơn với mẹ, tôi đã tặng mẹ chiếc khăn len tự đan."
            },
            {
                "ja": "選手たちは祈りを込めて試合に臨んだ。",
                "vi": "Các vận động viên bước vào trận đấu với tất cả niềm mong mỏi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を中心にして / 〜を中心に",
        "reading_kana": "〜をちゅうしんに（して）",
        "meaning_vi": "Lấy ~ làm trung tâm, chủ yếu tập trung vào ~",
        "formation_rule": "N + を中心に（して）",
        "explanation_vi": "Chỉ đối tượng, khu vực hoặc nhóm người đóng vai trò nòng cốt/trung tâm của một hoạt động hay sự việc.",
        "examples": [
            {
                "ja": "このカフェは若い女性を中心に人気がある。",
                "vi": "Quán cà phê này được yêu thích chủ yếu trong giới phụ nữ trẻ."
            },
            {
                "ja": "駅を中心に新しい商店街が広がっている。",
                "vi": "Khu phố mua sắm mới đang mở rộng lấy nhà ga làm trung tâm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜うちに",
        "reading_kana": "〜うちに",
        "meaning_vi": "Trong lúc ~ (tranh thủ trước khi trạng thái đổi; hoặc trong lúc đang làm thì có biến cố)",
        "formation_rule": "Vる・Vている・Vない / Aい / Aなな / Nの + うちに",
        "explanation_vi": "Có 2 sắc thái: (1) tranh thủ làm việc gì đó khi trạng thái hiện tại chưa thay đổi ('nhân lúc còn ~'); (2) trong quá trình làm việc A thì tự nhiên xảy ra biến đổi B.",
        "examples": [
            {
                "ja": "雨が降らないうちに、早く家へ帰りましょう。",
                "vi": "Nhân lúc trời chưa mưa, hãy mau về nhà thôi."
            },
            {
                "ja": "練習を続けているうちに、だんだん上手になった。",
                "vi": "Trong lúc kiên trì luyện tập, dần dần tôi đã giỏi lên."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜最中に / 〜最中だ",
        "reading_kana": "〜さいちゅうに / 〜さいちゅうだ",
        "meaning_vi": "Đúng lúc đang ~ (giữa chừng thì có việc bất ngờ chen vào)",
        "formation_rule": "Vている / Nの + 最中に",
        "explanation_vi": "Nhấn mạnh đúng thời điểm cao trào hoặc giữa lúc đang diễn ra hành động A thì đột nhiên có việc B xảy ra.",
        "examples": [
            {
                "ja": "大事な会議の最中に、携帯電話が鳴ってしまった。",
                "vi": "Đúng lúc đang họp quan trọng thì điện thoại di động lại reo lên."
            },
            {
                "ja": "今ちょうど晩ご飯を作っている最中です。",
                "vi": "Bây giờ đúng lúc tôi đang nấu bữa tối đây."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とたん（に）",
        "reading_kana": "〜とたん（に）",
        "meaning_vi": "Vừa mới ~ thì lập tức ~ (khoảnh khắc bất ngờ)",
        "formation_rule": "Vた + とたん（に）",
        "explanation_vi": "Diễn tả ngay khoảnh khắc hành động 1 vừa kết thúc thì hành động/trạng thái 2 bất ngờ xảy ra ngay lập tức. Vế sau không dùng câu ý chí hay mệnh lệnh.",
        "examples": [
            {
                "ja": "窓を開けたとたん、冷たい風が入ってきた。",
                "vi": "Vừa mở cửa sổ ra thì gió lạnh ùa vào ngay."
            },
            {
                "ja": "お酒を飲んだとたんに、顔が赤くなった。",
                "vi": "Vừa uống rượu xong lập tức mặt đỏ bừng lên."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ばかりに",
        "reading_kana": "〜ばかりに",
        "meaning_vi": "Chỉ tại vì ~ mà (dẫn đến kết quả đáng tiếc)",
        "formation_rule": "Thể thông thường (Aなな・Nな/である) + ばかりに",
        "explanation_vi": "Chỉ một nguyên nhân duy nhất tưởng nhỏ hoặc đáng tiếc dẫn đến hậu quả xấu, thể hiện sự hối hận, trách móc bản thân hoặc hoàn cảnh.",
        "examples": [
            {
                "ja": "嘘をついたばかりに、友達の信頼を失ってしまった。",
                "vi": "Chỉ vì lỡ nói dối mà tôi đã đánh mất lòng tin của bạn bè."
            },
            {
                "ja": "目覚まし時計をかけ忘れたばかりに、飛行機に乗り遅れた。",
                "vi": "Chỉ tại quên đặt đồng hồ báo thức mà tôi đã bị lỡ chuyến bay."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たばかり",
        "reading_kana": "〜たばかり",
        "meaning_vi": "Vừa mới ~ (theo cảm nhận của người nói)",
        "formation_rule": "Vた + ばかりだ / ばかりの + N",
        "explanation_vi": "Diễn tả việc vừa mới xảy ra cách đây không lâu theo cảm giác chủ quan của người nói (có thể vài phút, vài tuần hoặc vài tháng).",
        "examples": [
            {
                "ja": "日本へ来たばかりのころは、言葉が全然わからなかった。",
                "vi": "Hồi mới sang Nhật, tôi hoàn toàn không hiểu tiếng."
            },
            {
                "ja": "さっき昼ご飯を食べたばかりなのに、もうお腹がすいた。",
                "vi": "Rõ ràng vừa mới ăn trưa lúc nãy thế mà giờ lại đói rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜て以来",
        "reading_kana": "〜ていらい",
        "meaning_vi": "Kể từ sau khi ~ (trạng thái tiếp diễn đến hiện tại)",
        "formation_rule": "Vて + 以来 / N + 以来",
        "explanation_vi": "Lấy một mốc sự kiện trong quá khứ làm điểm bắt đầu và nhấn mạnh trạng thái đó kéo dài liên tục cho đến tận bây giờ.",
        "examples": [
            {
                "ja": "大学を卒業して以来、彼とは一度も会っていない。",
                "vi": "Kể từ khi tốt nghiệp đại học, tôi chưa gặp lại anh ấy lần nào."
            },
            {
                "ja": "去年の夏以来、こんなに暑い日は初めてだ。",
                "vi": "Kể từ mùa hè năm ngoái, đây là lần đầu tiên có ngày nóng thế này."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たびに",
        "reading_kana": "〜たびに",
        "meaning_vi": "Mỗi lần ~ thì lại ~",
        "formation_rule": "Vる / Nの + たびに",
        "explanation_vi": "Diễn tả hễ cứ lặp lại hành động hoặc sự việc ở vế 1 thì vế 2 cũng luôn xảy ra tương ứng.",
        "examples": [
            {
                "ja": "この曲を聴くたびに、高校時代のことを思い出す。",
                "vi": "Mỗi lần nghe bài hát này, tôi lại nhớ về thời cấp 3."
            },
            {
                "ja": "彼女は旅行のたびに、お土産を買ってきてくれる。",
                "vi": "Mỗi lần đi du lịch, cô ấy đều mua quà về cho tôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜際に / 〜際は",
        "reading_kana": "〜さいに / 〜さいは",
        "meaning_vi": "Khi ~, nhân dịp ~ (trang trọng hơn とき)",
        "formation_rule": "Vる・Vた / Nの + 際に（は）",
        "explanation_vi": "Cách nói trang trọng của 「ときに」, dùng trong hướng dẫn sử dụng, thông báo công cộng, giao tiếp lịch sự.",
        "examples": [
            {
                "ja": "お帰りの際は、忘れ物がないかご確認ください。",
                "vi": "Khi ra về, xin quý khách vui lòng kiểm tra xem có để quên đồ không."
            },
            {
                "ja": "飛行機に乗る際に、パスポートを見せなければなりません。",
                "vi": "Khi lên máy bay, phải xuất trình hộ chiếu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ところに / 〜ところへ / 〜ところを",
        "reading_kana": "〜ところに / 〜ところへ / 〜ところを",
        "meaning_vi": "Đúng lúc đang ~ thì (gặp tình huống chen ngang)",
        "formation_rule": "Vる・Vている・Vた + ところに・へ・を",
        "explanation_vi": "Nhấn mạnh thời điểm vừa đúng lúc chuẩn bị/đang/vừa mới làm gì đó. 「ところを」 thường đi với bị nhìn thấy, bị bắt gặp hoặc làm phiền.",
        "examples": [
            {
                "ja": "出かけようとしたところに、友達から電話がかかってきた。",
                "vi": "Đúng lúc tôi chuẩn bị ra khỏi nhà thì bạn gọi điện tới."
            },
            {
                "ja": "お忙しいところをわざわざ来ていただき、ありがとうございます。",
                "vi": "Cảm ơn anh đã cất công đến đúng lúc đang bận rộn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たところ",
        "reading_kana": "〜たところ",
        "meaning_vi": "Sau khi thử làm ~ thì (phát hiện ra kết quả)",
        "formation_rule": "Vた + ところ",
        "explanation_vi": "Diễn tả sau khi thực hiện một hành động (hỏi, kiểm tra, thử làm) thì nhận được kết quả/thông tin bất ngờ hoặc mới mẻ.",
        "examples": [
            {
                "ja": "駅員に聞いたところ、次の電車は10分後だそうだ。",
                "vi": "Sau khi hỏi nhân viên nhà ga thì được biết chuyến tàu tiếp theo là 10 phút nữa."
            },
            {
                "ja": "医者に診てもらったところ、ただの風邪だと言われた。",
                "vi": "Sau khi đi bác sĩ khám thì được bảo chỉ là cảm nhẹ thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜きり",
        "reading_kana": "〜きり",
        "meaning_vi": "Kể từ lần đó ~ mãi không; chỉ có ~",
        "formation_rule": "Vた + きり / N + きり",
        "explanation_vi": "Đi với Vた chỉ một hành động xảy ra rồi giữ nguyên trạng thái đó không tiếp diễn nữa; đi với N/số từ mang nghĩa 'chỉ có từng ấy thôi'.",
        "examples": [
            {
                "ja": "彼は部屋に入ったきり、一歩も出てこない。",
                "vi": "Anh ấy vào phòng từ lúc đó đến giờ không bước ra lấy một bước."
            },
            {
                "ja": "今日は二人きりでお祝いをしましょう。",
                "vi": "Hôm nay hãy chỉ có hai chúng ta cùng ăn mừng thôi nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜っぱなし",
        "reading_kana": "〜っぱなし",
        "meaning_vi": "Cứ để nguyên trạng thái đó mà không dọn/tắt (sắc thái chê trách)",
        "formation_rule": "Vます (bỏ ます) + っぱなしだ / っぱなしにする",
        "explanation_vi": "Diễn tả hành động sau khi làm xong cứ để mặc nguyên như vậy không xử lý tiếp, thường mang hàm ý bất cẩn hoặc phàn nàn.",
        "examples": [
            {
                "ja": "電気をつけっぱなしにして寝てしまった。",
                "vi": "Tôi đã để nguyên đèn sáng như thế mà ngủ quên mất."
            },
            {
                "ja": "冷蔵庫のドアが開けっぱなしになっていますよ。",
                "vi": "Cửa tủ lạnh đang bị mở toang kìa bạn ơi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜まま",
        "reading_kana": "〜まま",
        "meaning_vi": "Giữ nguyên trạng thái ~ mà làm việc khác",
        "formation_rule": "Vた・Vない / Aい / Aなな / Nの + まま",
        "explanation_vi": "Trung tính hơn 「っぱなし」, chỉ trạng thái hiện có được giữ nguyên không thay đổi khi hành động tiếp theo diễn ra.",
        "examples": [
            {
                "ja": "靴を履いたまま、部屋に入ってはいけません。",
                "vi": "Không được đi nguyên giày vào trong phòng."
            },
            {
                "ja": "この町は10年前と変わらないままだ。",
                "vi": "Thị trấn này vẫn giữ nguyên vẹn như 10 năm trước."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かけだ / 〜かける",
        "reading_kana": "〜かけだ / 〜かける",
        "meaning_vi": "Đang làm dở dang, suýt nữa thì ~",
        "formation_rule": "Vます (bỏ ます) + かける / かけの + N / かけだ",
        "explanation_vi": "Chỉ hành động đã bắt đầu nhưng chưa hoàn thành (đang ăn dở, đang đọc dở) hoặc suýt xảy ra.",
        "examples": [
            {
                "ja": "机の上に読みかけの本が置いてある。",
                "vi": "Trên bàn có đặt cuốn sách đang đọc dở."
            },
            {
                "ja": "さっき何か言いかけたのに、急にやめてしまった。",
                "vi": "Lúc nãy định nói gì đó dở chừng rồi lại thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てからでないと / 〜てからでなければ",
        "reading_kana": "〜てからでないと",
        "meaning_vi": "Nếu không làm ~ trước thì không thể ~",
        "formation_rule": "Vて + からでないと / からでなければ",
        "explanation_vi": "Nhấn mạnh điều kiện tiên quyết theo trình tự: phải hoàn thành bước A trước rồi mới có thể làm bước B.",
        "examples": [
            {
                "ja": "両親に相談してからでないと、返事ができません。",
                "vi": "Nếu chưa bàn bạc với bố mẹ trước thì tôi không thể trả lời được."
            },
            {
                "ja": "実物を見てからでなければ、買うかどうか決められない。",
                "vi": "Nếu không xem tận mắt hàng thật thì không thể quyết định mua hay không."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ついでに",
        "reading_kana": "〜ついでに",
        "meaning_vi": "Nhân tiện ~ (làm việc A kết hợp làm luôn việc B)",
        "formation_rule": "Vる・Vた / Nの + ついでに",
        "explanation_vi": "Nhân cơ hội đang làm việc chính A thì tiện thể làm thêm việc phụ B cùng lúc để tiết kiệm công sức.",
        "examples": [
            {
                "ja": "散歩のついでに、ポストに手紙を出してきた。",
                "vi": "Nhân tiện đi dạo, tôi đã bỏ thư vào hòm thư luôn."
            },
            {
                "ja": "スーパーへ行くついでに、牛乳も買ってきてくれない？",
                "vi": "Nhân tiện đi siêu thị, mua giúp mình hộp sữa luôn được không?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜おかげで / 〜おかげだ",
        "reading_kana": "〜おかげで / 〜おかげだ",
        "meaning_vi": "Nhờ có ~ mà (kết quả tốt đẹp)",
        "formation_rule": "Thể thông thường (Aなな・Nの) + おかげで",
        "explanation_vi": "Diễn tả nguyên nhân dẫn đến kết quả tích cực, mang sắc thái biết ơn. Đôi khi dùng mỉa mai nhưng chủ yếu là nghĩa tích cực.",
        "examples": [
            {
                "ja": "先生のご指導のおかげで、無事にN3に合格できました。",
                "vi": "Nhờ sự hướng dẫn của thầy cô mà em đã đỗ N3 thuận lợi."
            },
            {
                "ja": "毎日早起きしているおかげで、朝の時間を有効に使える。",
                "vi": "Nhờ dậy sớm mỗi ngày mà tôi có thể tận dụng hiệu quả thời gian buổi sáng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜せいで / 〜せいだ / 〜せいか",
        "reading_kana": "〜せいで / 〜せいか",
        "meaning_vi": "Tại vì ~ mà (kết quả xấu); có lẽ tại ~ mà",
        "formation_rule": "Thể thông thường (Aなな・Nの) + せいで / せいか",
        "explanation_vi": "Diễn tả nguyên nhân gây ra hậu quả tiêu cực, thường mang thái độ đổ lỗi hoặc phàn nàn. 「せいか」 mang nghĩa suy đoán 'không biết có phải tại ~ không mà...'.",
        "examples": [
            {
                "ja": "夜更かししたせいで、今朝は頭が痛い。",
                "vi": "Tại thức khuya nên sáng nay tôi bị đau đầu."
            },
            {
                "ja": "年のせいか、最近人の名前がなかなか思い出せない。",
                "vi": "Chẳng biết có phải do tuổi tác không mà dạo này tôi khó nhớ tên người quá."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことから",
        "reading_kana": "〜ことから",
        "meaning_vi": "Từ việc ~ (nên dẫn đến tên gọi, suy đoán hoặc nhận định)",
        "formation_rule": "Thể thông thường (Aな・Nである) + ことから",
        "explanation_vi": "Nêu căn cứ hoặc nguồn gốc để giải thích lý do đặt tên, lý do nảy sinh một nhận xét hay kết luận.",
        "examples": [
            {
                "ja": "形が富士山に似ていることから、この山はそう呼ばれている。",
                "vi": "Vì hình dáng giống núi Phú Sĩ nên ngọn núi này được gọi như vậy."
            },
            {
                "ja": "道が濡れていることから、夜中に雨が降ったことがわかる。",
                "vi": "Từ việc mặt đường ướt có thể biết đêm qua trời đã mưa."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ために / 〜ため（に）",
        "reading_kana": "〜ために",
        "meaning_vi": "Vì mục đích ~; do nguyên nhân ~",
        "formation_rule": "Vる / Nの + ために (mục đích) | Thể thông thường (Aなな・Nの) + ために (nguyên nhân)",
        "explanation_vi": "Dùng cho cả mục đích ('để ~') và nguyên nhân trang trọng ('do ~ mà dẫn đến kết quả').",
        "examples": [
            {
                "ja": "台風が近づいているため、午後の電車はすべて運休になった。",
                "vi": "Do bão đang đến gần nên toàn bộ tàu điện buổi chiều đã ngừng chạy."
            },
            {
                "ja": "将来のために、今から少しずつ貯金をしている。",
                "vi": "Vì tương lai, ngay từ bây giờ tôi đang tiết kiệm từng chút một."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜によって（は）",
        "reading_kana": "〜によって（は）",
        "meaning_vi": "Tùy từng ~ (có trường hợp ngoại lệ / khác biệt)",
        "formation_rule": "N + によっては",
        "explanation_vi": "Khác với 「によって」 chung chung, 「によっては」 nhấn mạnh rằng 'tùy từng trường hợp cụ thể mà kết quả có thể khác biệt hoặc đặc biệt'.",
        "examples": [
            {
                "ja": "人によっては、この薬を飲むと眠くなることがある。",
                "vi": "Tùy từng người mà khi uống thuốc này có thể sẽ bị buồn ngủ."
            },
            {
                "ja": "天気によっては、明日の運動会は中止になるかもしれません。",
                "vi": "Tùy theo thời tiết mà hội thao ngày mai có thể bị hủy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜からこそ",
        "reading_kana": "〜からこそ",
        "meaning_vi": "Chính bởi vì ~ nên mới ~",
        "formation_rule": "Thể thông thường (Aなだ・Nだ) + からこそ",
        "explanation_vi": "Nhấn mạnh mạnh mẽ lý do duy nhất/quan trọng nhất dẫn đến kết quả ở vế sau ('chính vì A chứ không phải gì khác').",
        "examples": [
            {
                "ja": "君のことを心配しているからこそ、厳しく注意するんだ。",
                "vi": "Chính vì lo lắng cho cậu nên tôi mới nhắc nhở nghiêm khắc như vậy."
            },
            {
                "ja": "難しいからこそ、挑戦する価値があると思う。",
                "vi": "Chính vì khó nên tôi mới thấy đáng để thử thách."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜あまり",
        "reading_kana": "〜あまり",
        "meaning_vi": "Vì quá ~ đến mức (xảy ra phản ứng ngoài kiểm soát)",
        "formation_rule": "Vる・Vた / Aなな / Nの + あまり",
        "explanation_vi": "Diễn tả cảm xúc hoặc trạng thái đạt mức cực độ dẫn đến một hành động hay kết quả bất thường (thường không mong muốn).",
        "examples": [
            {
                "ja": "緊張のあまり、スピーチの内容を忘れてしまった。",
                "vi": "Vì quá căng thẳng mà tôi quên sạch nội dung bài phát biểu."
            },
            {
                "ja": "嬉しさのあまり、思わず涙が出てしまった。",
                "vi": "Vì quá vui sướng đến mức bất giác rơi nước mắt."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことだから",
        "reading_kana": "〜ことだから",
        "meaning_vi": "Vì là người vốn ~ nên chắc chắn sẽ ~",
        "formation_rule": "Nの + ことだから",
        "explanation_vi": "Dựa vào tính cách hoặc thói quen thường ngày của một người để suy đoán điều gì đó chắc chắn xảy ra với họ.",
        "examples": [
            {
                "ja": "まじめな田中さんのことだから、きっと時間通りに来るだろう。",
                "vi": "Vì là anh Tanaka vốn nghiêm túc nên chắc chắn anh ấy sẽ đến đúng giờ."
            },
            {
                "ja": "忘れっぽい彼のことだから、また傘を置き忘れたに違いない。",
                "vi": "Vì là cậu ấy vốn hay quên nên chắc hẳn lại để quên ô nữa rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものだから / 〜もんだから",
        "reading_kana": "〜ものだから",
        "meaning_vi": "Tại vì ~ (trình bày lý do cá nhân để biện minh/xin lỗi)",
        "formation_rule": "Thể thông thường (Aなな・Nな) + ものだから",
        "explanation_vi": "Dùng trong hội thoại để giải thích nguyên nhân có phần phân bua, biện minh cho việc ngoài ý muốn. Dạng thân mật là 「もんだから」.",
        "examples": [
            {
                "ja": "道がすごく混んでいたものですから、遅れてしまいました。",
                "vi": "Tại vì đường tắc quá nên tôi đã bị đến muộn ạ."
            },
            {
                "ja": "あまりに安かったもんだから、つい買いすぎてしまった。",
                "vi": "Tại vì nó rẻ quá mức nên tôi lỡ tay mua nhiều quá."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜につき",
        "reading_kana": "〜につき",
        "meaning_vi": "Do ~ (thông báo trang trọng); mỗi ~ (đơn vị)",
        "formation_rule": "N + につき",
        "explanation_vi": "Dùng trên biển báo, thông báo văn bản để nêu lý do ('do đang sửa chữa nên...'); hoặc đi sau số lượng mang nghĩa 'mỗi ~'.",
        "examples": [
            {
                "ja": "ただいま改装中につき、臨時休業しております。",
                "vi": "Hiện tại do đang sửa chữa nâng cấp nên chúng tôi tạm nghỉ."
            },
            {
                "ja": "見学はお一人様につき千円かかります。",
                "vi": "Phí tham quan là 1.000 yên cho mỗi khách."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てばかりいる",
        "reading_kana": "〜てばかりいる",
        "meaning_vi": "Suốt ngày chỉ toàn ~ (hành động lặp lại, mang ý phê phán)",
        "formation_rule": "Vて + ばかりいる",
        "explanation_vi": "Chỉ việc ai đó cứ lặp đi lặp lại mãi một hành động (thường là tiêu cực hoặc lười biếng) mà không chịu làm việc khác.",
        "examples": [
            {
                "ja": "弟は勉強もしないで、ゲームをしてばかりいる。",
                "vi": "Em trai tôi chẳng chịu học hành gì, suốt ngày chỉ chơi game."
            },
            {
                "ja": "文句を言ってばかりいないで、自分でやってみたらどうですか。",
                "vi": "Đừng có suốt ngày chỉ phàn nàn nữa, sao bạn không thử tự làm xem?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にもかかわらず",
        "reading_kana": "〜にもかかわらず",
        "meaning_vi": "Mặc dù ~ nhưng vẫn ~ (trang trọng)",
        "formation_rule": "Thể thông thường (Aな・N + である) / N + にもかかわらず",
        "explanation_vi": "Cách nói trang trọng của 「のに」, diễn tả kết quả ở vế sau trái ngược hoàn toàn với điều đáng lẽ phải xảy ra theo vế trước.",
        "examples": [
            {
                "ja": "大雨が降っているにもかかわらず、試合は予定通り行われた。",
                "vi": "Mặc dù trời đang mưa to nhưng trận đấu vẫn được tiến hành đúng lịch."
            },
            {
                "ja": "何度も注意したにもかかわらず、彼は同じミスを繰り返した。",
                "vi": "Mặc dù đã nhắc nhở nhiều lần nhưng anh ta vẫn lặp lại lỗi cũ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものの",
        "reading_kana": "〜ものの",
        "meaning_vi": "Tuy là ~ nhưng mà ~ (thừa nhận sự thật rồi nêu điều trái ngược)",
        "formation_rule": "Thể thông thường (Aなな・Nである) + ものの",
        "explanation_vi": "Công nhận nội dung vế trước là đúng nhưng vế sau lại có tình trạng chưa như kỳ vọng hoặc trái ngược. Hay dùng trong văn viết và phát biểu.",
        "examples": [
            {
                "ja": "大学に入学したものの、将来何をしたいかまだ決まっていない。",
                "vi": "Tuy đã vào đại học rồi nhưng tôi vẫn chưa quyết định tương lai muốn làm gì."
            },
            {
                "ja": "春になったものの、朝晩はまだかなり寒い。",
                "vi": "Tuy đã sang xuân nhưng sáng sớm và buổi tối vẫn còn khá lạnh."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜くせに",
        "reading_kana": "〜くせに",
        "meaning_vi": "Thế mà lại ~, mang tiếng là ~ mà (chê trách gay gắt)",
        "formation_rule": "Thể thông thường (Aなな・Nの) + くせに",
        "explanation_vi": "Mang sắc thái coi thường, bực bội, chê trách khi hành động của ai đó mâu thuẫn với thân phận hoặc lời họ nói. Không dùng trong ngữ cảnh lịch sự với người trên.",
        "examples": [
            {
                "ja": "自分では何もしないくせに、他人の文句ばかり言う。",
                "vi": "Bản thân chẳng làm gì cả thế mà suốt ngày chỉ chê bai người khác."
            },
            {
                "ja": "漢字も読めないくせに、難しい新聞を買ってきた。",
                "vi": "Chữ Hán còn chẳng đọc nổi thế mà lại mua tờ báo khó về."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わりに（は）",
        "reading_kana": "〜わりに（は）",
        "meaning_vi": "Tuy ~ nhưng tương đối ~ (khác với mức kỳ vọng thông thường)",
        "formation_rule": "Thể thông thường (Aなな・Nの) + わりに（は）",
        "explanation_vi": "So sánh kết quả thực tế với tiêu chuẩn thông thường suy ra từ vế trước ('tuy giá rẻ nhưng ngon hơn hẳn mức giá đó').",
        "examples": [
            {
                "ja": "このレストランは値段が安いわりに、料理がとても美味しい。",
                "vi": "Nhà hàng này tuy giá rẻ nhưng món ăn lại rất ngon."
            },
            {
                "ja": "彼は勉強していないわりには、テストの点数がいい。",
                "vi": "So với việc chẳng chịu học thì điểm thi của cậu ấy khá cao đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜といっても",
        "reading_kana": "〜といっても",
        "meaning_vi": "Tuy nói là ~ nhưng thực ra (không đến mức đó)",
        "formation_rule": "Thể thông thường + といっても",
        "explanation_vi": "Dùng để điều chỉnh lại cách hiểu của người nghe, tránh hiểu quá mức về danh từ hoặc trạng thái vừa nêu.",
        "examples": [
            {
                "ja": "料理ができるといっても、簡単なカレーが作れる程度です。",
                "vi": "Tuy nói là biết nấu ăn nhưng thực ra chỉ ở mức nấu được món cà ri đơn giản thôi."
            },
            {
                "ja": "夏休みといっても、毎日バイトで全然休めない。",
                "vi": "Tuy gọi là nghỉ hè nhưng ngày nào cũng đi làm thêm nên chẳng được nghỉ chút nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ながら（も）",
        "reading_kana": "〜ながら（も）",
        "meaning_vi": "Tuy ~ nhưng vẫn ~ (nhấn mạnh mâu thuẫn)",
        "formation_rule": "Vます (bỏ ます) / Aい / Aな / N + ながら（も）",
        "explanation_vi": "Ngoài nghĩa 'vừa làm A vừa làm B', 「ながらも」 khi đi với tính từ, danh từ hoặc động từ trạng thái mang nghĩa nhượng bộ 'tuy ~ nhưng vẫn ~'.",
        "examples": [
            {
                "ja": "狭いながらも、自分だけの部屋を持てて嬉しい。",
                "vi": "Tuy nhỏ hẹp nhưng có được căn phòng riêng của mình tôi rất vui."
            },
            {
                "ja": "悪いと知りながらも、つい甘いものを食べてしまう。",
                "vi": "Tuy biết là không tốt nhưng tôi vẫn lỡ ăn đồ ngọt."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜どころか",
        "reading_kana": "〜どころか",
        "meaning_vi": "Đừng nói là ~, thậm chí còn ~ (mức độ trái ngược hoặc vượt xa)",
        "formation_rule": "Thể thông thường (Aな・N) + どころか",
        "explanation_vi": "Phủ định mạnh mức độ ở vế 1 để đưa ra sự thật tệ hơn hẳn hoặc vượt trội hơn hẳn ở vế 2.",
        "examples": [
            {
                "ja": "ボーナスが増えるどころか、今年は半分に減らされた。",
                "vi": "Đừng nói là tăng thưởng, năm nay còn bị giảm đi một nửa."
            },
            {
                "ja": "彼は日本語が話せるどころか、小説まで書けるそうだ。",
                "vi": "Đừng nói là chỉ biết nói tiếng Nhật, nghe đâu anh ấy còn viết được cả tiểu thuyết."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にしては",
        "reading_kana": "〜にしては",
        "meaning_vi": "So với tư cách/mức độ ~ thì (kết quả bất ngờ)",
        "formation_rule": "Thể thông thường / N + にしては",
        "explanation_vi": "Khác với 「わりに」 (so sánh tỷ lệ), 「にしては」 lấy một tiêu chuẩn/đối tượng cụ thể (tuổi tác, kinh nghiệm, thân phận) để nêu sự ngạc nhiên vì kết quả không giống thông thường.",
        "examples": [
            {
                "ja": "日本に来てまだ半年にしては、日本語がとても上手だ。",
                "vi": "So với việc mới đến Nhật được nửa năm thì tiếng Nhật của bạn quá giỏi."
            },
            {
                "ja": "小学生にしては、ずいぶん大人っぽい考え方をするね。",
                "vi": "So với một học sinh tiểu học thì em ấy suy nghĩ chững chạc thật đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てもかまわない",
        "reading_kana": "〜てもかまわない",
        "meaning_vi": "Dù ~ cũng không sao, không thành vấn đề",
        "formation_rule": "Vて / Aくて / Aなで / Nで + もかまわない",
        "explanation_vi": "Diễn tả sự cho phép hoặc thái độ không bận tâm trước một hành động hay tình huống.",
        "examples": [
            {
                "ja": "時間がなければ、明日の提出でもかまいませんよ。",
                "vi": "Nếu không có thời gian thì nộp vào ngày mai cũng không sao đâu."
            },
            {
                "ja": "結果がどうなってもかまわないから、全力でやってみよう。",
                "vi": "Kết quả có ra sao cũng chẳng sao, hãy thử làm hết sức xem nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たとしても / 〜としても",
        "reading_kana": "〜としても",
        "meaning_vi": "Giả sử có ~ đi chăng nữa thì vẫn ~",
        "formation_rule": "Thể thông thường + としても",
        "explanation_vi": "Đặt ra một giả thiết nhượng bộ ('cho dù đúng là như thế đi nữa') để khẳng định vế sau vẫn không thay đổi.",
        "examples": [
            {
                "ja": "今から急いで行ったとしても、終電には間に合わないだろう。",
                "vi": "Cho dù bây giờ có vội vã đi nữa thì chắc cũng không kịp chuyến tàu cuối đâu."
            },
            {
                "ja": "たとえ失敗したとしても、いい経験になるはずだ。",
                "vi": "Giả sử có thất bại đi nữa thì chắc chắn cũng sẽ thành kinh nghiệm quý báu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜さえ〜ば / 〜さえ〜たら",
        "reading_kana": "〜さえ〜ば",
        "meaning_vi": "Chỉ cần ~ thôi thì (mọi việc khác đều ổn)",
        "formation_rule": "N + さえ + Vば / Aければ / Aななら | Vます + さえすれば",
        "explanation_vi": "Nêu điều kiện tối thiểu cần thiết nhất: chỉ cần đáp ứng được điều đó thôi thì kết quả mong muốn sẽ đạt được.",
        "examples": [
            {
                "ja": "体さえ健康であれば、何でもできると思う。",
                "vi": "Tôi nghĩ chỉ cần cơ thể khỏe mạnh thôi thì việc gì cũng làm được."
            },
            {
                "ja": "漢字を覚えさえすれば、この本は簡単に読めるよ。",
                "vi": "Chỉ cần nhớ được chữ Hán thôi thì cuốn sách này đọc dễ ợt ấy mà."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜なら",
        "reading_kana": "〜なら",
        "meaning_vi": "Nếu là ~ thì (dựa trên chủ đề người đối diện vừa nhắc hoặc đưa lời khuyên)",
        "formation_rule": "Thể thông thường (Aな・N không だ) + なら",
        "explanation_vi": "Dùng để đón nhận chủ đề từ lời người khác rồi đưa ra lời khuyên, ý kiến hoặc thông tin phù hợp nhất với điều kiện đó.",
        "examples": [
            {
                "ja": "日本の歴史を勉強したいなら、この本が一番おすすめだ。",
                "vi": "Nếu bạn muốn học lịch sử Nhật Bản thì cuốn sách này là đáng giới thiệu nhất."
            },
            {
                "ja": "富士山に登るなら、7月か8月がいいですよ。",
                "vi": "Nếu leo núi Phú Sĩ thì đi vào tháng 7 hoặc tháng 8 là đẹp đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ほど / 〜ほど〜ない",
        "reading_kana": "〜ほど",
        "meaning_vi": "Đến mức ~; không ~ bằng ~; càng ~ càng ~",
        "formation_rule": "Vる・Vない / Aい / N + ほど | Vば + Vる + ほど",
        "explanation_vi": "Có 3 cách dùng: (1) ví von mức độ cao ('đau đến mức không ngủ được'); (2) so sánh không bằng ('không có gì vui bằng ~'); (3) cấu trúc 「〜ば〜ほど」 ('càng ~ càng ~').",
        "examples": [
            {
                "ja": "昨日は歩けないほど疲れていた。",
                "vi": "Hôm qua tôi mệt đến mức không bước nổi."
            },
            {
                "ja": "日本語は勉強すればするほど面白くなる。",
                "vi": "Tiếng Nhật càng học càng thấy thú vị."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜くらい / 〜ぐらい",
        "reading_kana": "〜くらい",
        "meaning_vi": "Đến mức ~ (mức độ lớn hoặc nhỏ coi nhẹ)",
        "formation_rule": "Thể thông thường / N + くらい",
        "explanation_vi": "Nêu mức độ ví dụ: có thể dùng để nhấn mạnh mức độ cao ('khóc đến mức...') hoặc mức độ tối thiểu/nhẹ nhàng ('ít nhất cũng làm được việc nhỏ cỡ đó').",
        "examples": [
            {
                "ja": "自分の部屋を片付けるくらい、自分ですべきだ。",
                "vi": "Cỡ việc dọn phòng của mình thì ít ra cũng nên tự làm lấy."
            },
            {
                "ja": "涙が出るくらい笑った。",
                "vi": "Tôi đã cười đến mức chảy cả nước mắt."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ばかりでなく",
        "reading_kana": "〜ばかりでなく",
        "meaning_vi": "Không chỉ ~ mà còn ~",
        "formation_rule": "Thể thông thường (Aなな・Nである) + ばかりでなく",
        "explanation_vi": "Mở rộng thông tin theo chiều tăng tiến ('không chỉ có A mà còn có cả B nữa'), trang trọng hơn 「だけでなく」.",
        "examples": [
            {
                "ja": "彼は英語ばかりでなく、フランス語も流暢に話せる。",
                "vi": "Anh ấy không chỉ nói được tiếng Anh mà còn nói trôi chảy cả tiếng Pháp."
            },
            {
                "ja": "このアプリは便利なばかりでなく、無料で使用できる。",
                "vi": "Ứng dụng này không chỉ tiện lợi mà còn có thể sử dụng miễn phí."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ばかりか",
        "reading_kana": "〜ばかりか",
        "meaning_vi": "Không những ~ mà thậm chí còn ~ (mức độ mạnh hơn ばかりでなく)",
        "formation_rule": "Thể thông thường (Aな・N) + ばかりか",
        "explanation_vi": "Nhấn mạnh mức độ gây bất ngờ ở vế sau ('không những A mà ngay cả B cũng...').",
        "examples": [
            {
                "ja": "風邪で熱があるばかりか、のども痛くて声が出ない。",
                "vi": "Không những bị cảm sốt mà cổ họng còn đau đến mức không ra tiếng."
            },
            {
                "ja": "彼は遅刻したばかりか、謝りもしなかった。",
                "vi": "Anh ta không những đi muộn mà còn chẳng thèm xin lỗi một câu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に限らず",
        "reading_kana": "〜にかぎらず",
        "meaning_vi": "Không giới hạn ở ~ mà còn rộng hơn thế",
        "formation_rule": "N + に限らず",
        "explanation_vi": "Mở rộng phạm vi đối tượng ra ngoài phạm vi thường thấy ('không chỉ riêng đối tượng A mà tất cả...').",
        "examples": [
            {
                "ja": "このアニメは子どもに限らず、大人にも人気がある。",
                "vi": "Bộ phim hoạt hình này không chỉ giới hạn ở trẻ em mà người lớn cũng rất thích."
            },
            {
                "ja": "スポーツに限らず、何事にも基礎が大切だ。",
                "vi": "Không chỉ riêng thể thao, ở bất cứ việc gì thì nền tảng cơ bản cũng rất quan trọng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に限って",
        "reading_kana": "〜にかぎって",
        "meaning_vi": "Đúng lúc/đúng ngày ~ thì lại ~ (xui xẻo); riêng đối với ~ thì chắc chắn không",
        "formation_rule": "N + に限って",
        "explanation_vi": "Hai nghĩa đặc trưng: (1) đúng vào hôm cần nhất lại gặp sự cố ('hôm nay quên ô thì trời lại mưa'); (2) tin tưởng tuyệt đối vào ai đó ('riêng người đó thì không bao giờ làm thế').",
        "examples": [
            {
                "ja": "傘を持ってこなかった日に限って、急に雨が降る。",
                "vi": "Đúng hôm không mang ô theo thì trời lại đổ mưa bất chợt."
            },
            {
                "ja": "うちの子に限って、そんな悪いことをするはずがない。",
                "vi": "Riêng con nhà tôi thì không đời nào làm chuyện xấu như vậy đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に限り",
        "reading_kana": "〜にかぎり",
        "meaning_vi": "Chỉ giới hạn trong ~ (thông báo, quảng cáo)",
        "formation_rule": "N + に限り",
        "explanation_vi": "Dùng trong thông báo khuyến mãi, ưu đãi hoặc quy định giới hạn đối tượng/thời gian áp dụng.",
        "examples": [
            {
                "ja": "本日ご来店の先着100名様に限り、粗品を差し上げます。",
                "vi": "Chỉ áp dụng cho 100 khách hàng đầu tiên đến cửa hàng hôm nay, xin gửi tặng một phần quà nhỏ."
            },
            {
                "ja": "会員の方に限り、割引価格でご利用いただけます。",
                "vi": "Chỉ dành riêng cho hội viên mới được sử dụng với mức giá ưu đãi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ばかり",
        "reading_kana": "〜ばかり",
        "meaning_vi": "Toàn là ~; khoảng chừng ~",
        "formation_rule": "N / Vて + ばかり | Số lượng + ばかり",
        "explanation_vi": "Khi đi sau danh từ chỉ sự tập trung duy nhất một thứ ('toàn người trẻ'), khi đi sau số từ chỉ ước lượng ('khoảng 10 phút').",
        "examples": [
            {
                "ja": "このクラスは留学生ばかりで、とても国際的だ。",
                "vi": "Lớp học này toàn là du học sinh nên rất mang tính quốc tế."
            },
            {
                "ja": "10分ばかりお待ちいただけますか。",
                "vi": "Quý khách có thể đợi khoảng 10 phút được không ạ?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜だけ（でなく）",
        "reading_kana": "〜だけで（は）なく",
        "meaning_vi": "Không chỉ ~ mà còn ~; hết mức có thể",
        "formation_rule": "Vる / Aい / Aなな / N + だけでなく | Vられる・したい + だけ",
        "explanation_vi": "Dùng để bổ sung thông tin ở dạng cơ bản, hoặc kết hợp dạng khả năng/ý muốn mang nghĩa 'hết mức có thể' (「できるだけ」「食べたいだけ」).",
        "examples": [
            {
                "ja": "彼は頭がいいだけでなく、性格も優しい。",
                "vi": "Anh ấy không chỉ thông minh mà tính cách cũng rất tốt bụng."
            },
            {
                "ja": "好きなだけ食べてもいいですよ。",
                "vi": "Bạn cứ ăn bao nhiêu tùy thích nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜くらいなら",
        "reading_kana": "〜くらいなら",
        "meaning_vi": "Thà ~ còn hơn là phải ~ (so sánh hai lựa chọn đều tệ)",
        "formation_rule": "Vる + くらいなら",
        "explanation_vi": "Diễn tả sự lựa chọn cực chẳng đã: nếu phải làm điều tệ hại ở vế trước thì thà chọn làm điều ở vế sau còn hơn.",
        "examples": [
            {
                "ja": "あんな人に頭を下げるくらいなら、一人でやったほうがましだ。",
                "vi": "Nếu phải cúi đầu nhờ vả loại người đó thì thà tự làm một mình còn hơn."
            },
            {
                "ja": "満員電車に乗るくらいなら、一時間歩いたほうがいい。",
                "vi": "Thà đi bộ một tiếng còn hơn phải chen chúc trên chuyến tàu đông nghẹt."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に違いない",
        "reading_kana": "〜にちがいない",
        "meaning_vi": "Chắc chắn là ~, không sai vào đâu được",
        "formation_rule": "Thể thông thường (Aな・N) + に違いない",
        "explanation_vi": "Thể hiện sự phán đoán chắc chắn chủ quan của người nói dựa trên suy luận hoặc bằng chứng mắt thấy tai nghe.",
        "examples": [
            {
                "ja": "部屋の電気がついているから、彼はもう帰っているに違いない。",
                "vi": "Vì đèn phòng đang sáng nên chắc chắn anh ấy đã về rồi."
            },
            {
                "ja": "あの二人はずっと一緒にいるから、恋人同士に違いない。",
                "vi": "Hai người kia lúc nào cũng ở cạnh nhau nên chắc chắn là người yêu rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜はずだ",
        "reading_kana": "〜はずだ",
        "meaning_vi": "Chắc hẳn là ~, đáng lý ra phải ~ (suy luận logic)",
        "formation_rule": "Vる・Vた・Vない / Aい / Aなな / Nの + はずだ",
        "explanation_vi": "Suy đoán có căn cứ logic, lịch trình hoặc quy luật khách quan ('theo lịch thì tàu phải đến rồi'). 「はずがない」 nghĩa là 'không thể nào có chuyện ~'.",
        "examples": [
            {
                "ja": "昨日メールを送ったから、もう読んでいるはずだ。",
                "vi": "Hôm qua tôi đã gửi email rồi nên hẳn là anh ấy đã đọc rồi."
            },
            {
                "ja": "鍵をかけたはずなのに、ドアが開いている。",
                "vi": "Rõ ràng đáng lẽ tôi đã khóa cửa rồi thế mà cửa lại đang mở."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜はずがない / 〜わけがない",
        "reading_kana": "〜はずがない / 〜わけがない",
        "meaning_vi": "Không đời nào ~, làm gì có chuyện ~",
        "formation_rule": "Vる・Vない / Aい / Aなな / Nの + はずがない | Thể thông thường + わけがない",
        "explanation_vi": "Phủ định mạnh mẽ khả năng xảy ra của một sự việc vì hoàn toàn phi lý hoặc trái với sự thật đã biết.",
        "examples": [
            {
                "ja": "こんなに難しい問題、小学生に解けるはずがない。",
                "vi": "Bài toán khó thế này, học sinh tiểu học không đời nào giải được."
            },
            {
                "ja": "あんなに練習したんだから、負けるわけがない。",
                "vi": "Đã luyện tập chăm chỉ đến thế thì làm gì có chuyện thua được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わけではない",
        "reading_kana": "〜わけではない",
        "meaning_vi": "Không hẳn là ~, không có nghĩa là ~ (phủ định một phần)",
        "formation_rule": "Thể thông thường (Aなな・Nな/の) + わけではない",
        "explanation_vi": "Dùng để bác bỏ nhẹ nhàng một suy luận cực đoan hoặc hiểu nhầm thường gặp ('tuy không thích lắm nhưng không hẳn là ghét').",
        "examples": [
            {
                "ja": "甘いものが嫌いなわけではないが、普段はあまり食べない。",
                "vi": "Không hẳn là tôi ghét đồ ngọt, nhưng bình thường ít khi ăn."
            },
            {
                "ja": "高い時計がいつも壊れにくいというわけではない。",
                "vi": "Không phải cứ đồng hồ đắt tiền là lúc nào cũng khó hỏng đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わけがない / 〜わけはない",
        "reading_kana": "〜わけがない",
        "meaning_vi": "Tuyệt đối không có lý do gì để ~",
        "formation_rule": "Thể thông thường (Aなな・Nの) + わけがない",
        "explanation_vi": "Phủ nhận hoàn toàn tính khả thi dựa trên lý lẽ thông thường.",
        "examples": [
            {
                "ja": "一度も行ったことがない場所を知っているわけがない。",
                "vi": "Nơi chưa từng đến bao giờ thì làm sao mà biết được chứ."
            },
            {
                "ja": "お金を払わずに手に入るわけがない。",
                "vi": "Không trả tiền mà có được thì làm gì có chuyện đó."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わけにはいかない",
        "reading_kana": "〜わけにはいかない",
        "meaning_vi": "Không thể làm ~ được (vì lý do đạo đức, quy tắc, trách nhiệm)",
        "formation_rule": "Vる + わけにはいかない",
        "explanation_vi": "Về mặt vật lý có thể làm được, nhưng vì hoàn cảnh xã hội, lời hứa, lương tâm hay trách nhiệm nên không được phép làm.",
        "examples": [
            {
                "ja": "友達との約束があるから、今日中に帰らないわけにはいかない。",
                "vi": "Vì có hẹn với bạn nên tôi không thể không về trong hôm nay được."
            },
            {
                "ja": "大切な秘密なので、誰にも話すわけにはいきません。",
                "vi": "Vì là bí mật quan trọng nên tôi không thể nói với ai được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ないわけにはいかない",
        "reading_kana": "〜ないわけにはいかない",
        "meaning_vi": "Không thể không ~, bắt buộc phải ~",
        "formation_rule": "Vない + わけにはいかない",
        "explanation_vi": "Phủ định kép mang nghĩa tuy không muốn nhưng vì hoàn cảnh, nghĩa vụ hoặc áp lực xã hội nên buộc phải làm.",
        "examples": [
            {
                "ja": "部長に頼まれた以上、引き受けないわけにはいかない。",
                "vi": "Một khi trưởng phòng đã nhờ thì tôi không thể không nhận lời."
            },
            {
                "ja": "来週試験があるので、今夜は勉強しないわけにはいかない。",
                "vi": "Tuần sau có kỳ thi nên tối nay tôi buộc phải học bài."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わけだ",
        "reading_kana": "〜わけだ",
        "meaning_vi": "Thảo nào ~, hóa ra là thế (kết luận đương nhiên)",
        "formation_rule": "Thể thông thường (Aなな・Nな/の) + わけだ",
        "explanation_vi": "Thể hiện sự vỡ lẽ hoặc đưa ra kết luận hợp logic từ các thông tin vừa nghe được.",
        "examples": [
            {
                "ja": "彼は10年も日本に住んでいたのか。日本語が上手なわけだ。",
                "vi": "Anh ấy sống ở Nhật tận 10 năm rồi à. Thảo nào tiếng Nhật giỏi thế."
            },
            {
                "ja": "毎日500円ずつ貯めれば、1ヶ月で1万5千円になるわけだ。",
                "vi": "Nếu mỗi ngày tiết kiệm 500 yên thì một tháng sẽ thành 15.000 yên đấy nhỉ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜そうだ (様態・伝聞)",
        "reading_kana": "〜そうだ",
        "meaning_vi": "Trông có vẻ sắp ~ (dự đoán); nghe nói là ~ (truyền đạt)",
        "formation_rule": "Vます・Aい(bỏ い)・Aな + そうだ (vẻ ngoài) | Thể thông thường + そうだ (nghe nói)",
        "explanation_vi": "Phân biệt rõ 2 cấu trúc: nối với thân từ diễn tả cảm nhận trực quan ('trông có vẻ ngon', 'sắp mưa'); nối với thể thông thường diễn tả tin nghe được từ nguồn khác.",
        "examples": [
            {
                "ja": "空が暗くなってきたから、今にも雨が降りそうだ。",
                "vi": "Bầu trời tối sầm lại rồi, trông sắp mưa đến nơi rồi."
            },
            {
                "ja": "天気予報によると、明日は雪が降るそうだ。",
                "vi": "Theo dự báo thời tiết, nghe nói ngày mai sẽ có tuyết rơi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようだ / 〜みたいだ",
        "reading_kana": "〜ようだ / 〜みたいだ",
        "meaning_vi": "Hình như là ~; giống như là ~",
        "formation_rule": "Thể thông thường (Aなな・Nの) + ようだ | Thể thông thường (Aな・N) + みたいだ",
        "explanation_vi": "Dùng để suy đoán dựa trên cảm giác/dấu hiệu thu nhận được hoặc ví von ('giống như ~'). 「みたいだ」 dùng nhiều trong khẩu ngữ thân mật.",
        "examples": [
            {
                "ja": "外が騒がしいですね。何か事故があったようです。",
                "vi": "Ngoài kia ồn ào quá nhỉ. Hình như có tai nạn gì đó rồi."
            },
            {
                "ja": "この人形はまるで本物の人間みたいだ。",
                "vi": "Con búp bê này trông giống hệt như người thật vậy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜らしい",
        "reading_kana": "〜らしい",
        "meaning_vi": "Nghe nói là ~ / có vẻ như ~; đúng chất ~",
        "formation_rule": "Thể thông thường (Aな・N) + らしい | N + らしい (đúng chất)",
        "explanation_vi": "Có 2 nghĩa: (1) suy đoán khách quan dựa trên tin đồn, thông tin nghe được hoặc quan sát; (2) đi sau N mang nghĩa thể hiện trọn vẹn tính chất điển hình của N ('đúng chất mùa xuân', 'ra dáng đàn ông').",
        "examples": [
            {
                "ja": "噂によると、来月から電車賃が上がるらしい。",
                "vi": "Theo tin đồn thì nghe nói từ tháng sau giá vé tàu điện sẽ tăng."
            },
            {
                "ja": "今日は暖かくて、やっと春らしい天気になった。",
                "vi": "Hôm nay ấm áp, cuối cùng thời tiết cũng ra dáng mùa xuân rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜っぽい",
        "reading_kana": "〜っぽい",
        "meaning_vi": "Trông giống như ~; hay ~ (dễ nổi tính xấu)",
        "formation_rule": "N / Vます (bỏ ます) / Aい(bỏ い) + っぽい",
        "explanation_vi": "Mang sắc thái khẩu ngữ: khi nối với N/A chỉ cảm giác 'hơi giống ~' ('trông trẻ con', 'hơi đen'); khi nối với Vます chỉ khuynh hướng dễ xảy ra ('hay quên', 'dễ nổi giận').",
        "examples": [
            {
                "ja": "彼はもう30歳なのに、考え方がまだ子どもっぽい。",
                "vi": "Anh ấy đã 30 tuổi rồi mà suy nghĩ vẫn còn trẻ con quá."
            },
            {
                "ja": "最近、怒りっぽい性格になったような気がする。",
                "vi": "Dạo này tôi có cảm giác tính mình trở nên dễ cáu gắt hơn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かもしれない",
        "reading_kana": "〜かもしれない",
        "meaning_vi": "Có lẽ là ~, biết đâu chừng ~",
        "formation_rule": "Thể thông thường (Aな・N) + かもしれない",
        "explanation_vi": "Diễn tả khả năng xảy ra ở mức độ không chắc chắn (khoảng 30-50%).",
        "examples": [
            {
                "ja": "道が混んでいるので、少し遅れるかもしれません。",
                "vi": "Vì đường đang đông nên có lẽ tôi sẽ đến muộn một chút."
            },
            {
                "ja": "もしかしたら、彼はもう帰ったかもしれない。",
                "vi": "Biết đâu chừng anh ấy đã về mất rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に決まっている",
        "reading_kana": "〜にきまっている",
        "meaning_vi": "Chắc chắn là ~ (khẳng định chủ quan mạnh)",
        "formation_rule": "Thể thông thường (Aな・N) + に決まっている",
        "explanation_vi": "Thể hiện niềm tin tuyệt đối của người nói vào một kết luận, mang sắc thái khẩu ngữ và chủ quan hơn 「に違いない」.",
        "examples": [
            {
                "ja": "こんなに雨が降ったら、今日の試合は中止に決まっている。",
                "vi": "Mưa to thế này thì trận đấu hôm nay chắc chắn bị hủy rồi."
            },
            {
                "ja": "プロと素人が戦ったら、プロが勝つに決まっている。",
                "vi": "Chuyên nghiệp đấu với nghiệp dư thì chắc chắn chuyên nghiệp thắng rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とは限らない",
        "reading_kana": "〜とはかぎらない",
        "meaning_vi": "Không nhất thiết là ~, chưa chắc đã ~",
        "formation_rule": "Thể thông thường (Aな・N) + とは限らない",
        "explanation_vi": "Phủ định một nhận định mang tính tuyệt đối, thường đi với 「いつも」「必ずしも」「みんな」.",
        "examples": [
            {
                "ja": "有名な店の料理が必ずしも美味しいとは限らない。",
                "vi": "Món ăn ở quán nổi tiếng chưa chắc lúc nào cũng ngon."
            },
            {
                "ja": "薬を飲んだからといって、すぐ治るとは限りません。",
                "vi": "Không phải cứ uống thuốc là nhất định khỏi ngay đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものか / 〜もんか",
        "reading_kana": "〜ものか",
        "meaning_vi": "Làm gì có chuyện ~! Đời nào mà ~!",
        "formation_rule": "Thể thông thường (Aなな・Nな) + ものか",
        "explanation_vi": "Phủ định cực mạnh đầy cảm xúc (tức giận, quyết tâm không bao giờ làm lại).",
        "examples": [
            {
                "ja": "あんな不親切な店へ、二度と行くものか。",
                "vi": "Cái cửa hàng bất lịch sự như thế, đời nào tôi thèm quay lại lần hai!"
            },
            {
                "ja": "これしきの失敗で諦めるもんか。",
                "vi": "Mới thất bại cỏn con thế này mà tôi chịu bỏ cuộc hay sao!"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜がちだ / 〜がちの",
        "reading_kana": "〜がちだ",
        "meaning_vi": "Hay có khuynh hướng ~ (thường mang nghĩa tiêu cực)",
        "formation_rule": "Vます (bỏ ます) / N + がちだ / がちな + N / がちに",
        "explanation_vi": "Chỉ một trạng thái không mong muốn dễ lặp đi lặp lại nhiều lần ('hay ốm', 'hay quên', 'dễ bị mây mù').",
        "examples": [
            {
                "ja": "一人暮らしをすると、野菜が不足しがちになる。",
                "vi": "Khi sống một mình, con người ta dễ có xu hướng bị thiếu rau xanh."
            },
            {
                "ja": "冬は天候が曇りがちで、洗濯物が乾きにくい。",
                "vi": "Mùa đông trời hay âm u nên quần áo khó khô."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜気味",
        "reading_kana": "〜ぎみ",
        "meaning_vi": "Có chút hơi ~, chớm bị ~",
        "formation_rule": "Vます (bỏ ます) / N + 気味だ / 気味の + N",
        "explanation_vi": "Diễn tả cảm giác nhẹ về một trạng thái (thường hơi tiêu cực hoặc sức khỏe/tiến độ: 'hơi cảm', 'hơi mệt', 'hơi chậm tiến độ').",
        "examples": [
            {
                "ja": "昨日から少し風邪気味なので、早く帰って休みます。",
                "vi": "Từ hôm qua tôi hơi chớm cảm rồi nên sẽ về sớm nghỉ ngơi."
            },
            {
                "ja": "最近食べ過ぎのせいか、少し太り気味だ。",
                "vi": "Chẳng biết có phải do dạo này ăn nhiều không mà tôi có vẻ hơi tăng cân."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜つつある",
        "reading_kana": "〜つつある",
        "meaning_vi": "Đang dần dần ~ (biến đổi liên tục theo một hướng)",
        "formation_rule": "Vます (bỏ ます) + つつある",
        "explanation_vi": "Dùng trong văn viết hoặc bản tin, nhấn mạnh một quá trình biến đổi đang diễn ra từng bước hướng tới trạng thái mới.",
        "examples": [
            {
                "ja": "景気は少しずつ回復しつつあると言われている。",
                "vi": "Người ta nói nền kinh tế đang dần dần phục hồi từng chút một."
            },
            {
                "ja": "古い伝統文化が次第に失われつつある。",
                "vi": "Văn hóa truyền thống lâu đời đang dần bị mai một."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜向け / 〜向き",
        "reading_kana": "〜むけ / 〜むき",
        "meaning_vi": "Dành cho đối tượng ~ (chủ đích); hợp với ~ (tính chất tự nhiên)",
        "formation_rule": "N + 向け（だ・の + N） | N + 向き（だ・の + N）",
        "explanation_vi": "Phân biệt chuẩn N3: 「向け」 nhấn mạnh sản phẩm/dịch vụ được thiết kế có chủ đích cho đối tượng đó; 「向き」 nhấn mạnh tính chất tự nhiên phù hợp với đối tượng đó.",
        "examples": [
            {
                "ja": "これは子ども向けに作られた安全なハサミです。",
                "vi": "Đây là chiếc kéo an toàn được sản xuất dành riêng cho trẻ em."
            },
            {
                "ja": "このアパートは駅に近くて、一人暮らし向きだ。",
                "vi": "Căn hộ này gần nhà ga nên rất phù hợp cho người sống một mình."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜だらけ",
        "reading_kana": "〜だらけ",
        "meaning_vi": "Đầy rẫy ~, toàn là ~ (thứ khó chịu, bẩn, lỗi)",
        "formation_rule": "N + だらけ（だ・の + N）",
        "explanation_vi": "Luôn mang sắc thái tiêu cực, khó chịu khi thấy thứ gì đó phủ kín hoặc xuất hiện quá nhiều (bùn đất, lỗi sai, vết thương, nợ nần).",
        "examples": [
            {
                "ja": "雨の中でサッカーをしたので、服が泥だらけになった。",
                "vi": "Vì đá bóng dưới trời mưa nên quần áo lấm lem toàn bùn đất."
            },
            {
                "ja": "彼の作文は漢字の間違いだらけだった。",
                "vi": "Bài văn của cậu ấy sai chi chít toàn lỗi chữ Hán."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜抜く",
        "reading_kana": "〜ぬく",
        "meaning_vi": "Kiên trì làm ~ đến cùng (vượt qua khó khăn)",
        "formation_rule": "Vます (bỏ ます) + 抜く",
        "explanation_vi": "Khác với 「きる」 (chỉ hoàn thành hết), 「ぬく」 nhấn mạnh sự nỗ lực bền bỉ vượt qua gian khó để đi đến đích cuối cùng.",
        "examples": [
            {
                "ja": "どんなにつらくても、最後までやり抜くと決めた。",
                "vi": "Dù vất vả thế nào, tôi đã quyết tâm làm đến cùng."
            },
            {
                "ja": "一晩中考え抜いた結果、いいアイデアが浮かんだ。",
                "vi": "Kết quả của việc suy nghĩ thấu suốt cả đêm là một ý tưởng hay đã nảy ra."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜始める / 〜出す / 〜続ける / 〜終わる",
        "reading_kana": "〜だす",
        "meaning_vi": "Bỗng nhiên bắt đầu ~ (đột ngột); sáng tạo ra ~",
        "formation_rule": "Vます (bỏ ます) + 出す",
        "explanation_vi": "Ngoài nghĩa tạo ra ('nghĩ ra', 'tìm ra'), 「〜出す」 diễn tả một sự việc bắt đầu xảy ra đột ngột ngoài dự đoán ('bỗng dưng khóc', 'bỗng nhiên mưa').",
        "examples": [
            {
                "ja": "さっきまで晴れていたのに、急に雨が降り出した。",
                "vi": "Mới lúc nãy trời còn nắng thế mà bỗng nhiên đổ mưa."
            },
            {
                "ja": "赤ちゃんが大きな声で泣き出して困った。",
                "vi": "Em bé bỗng dưng khóc toáng lên làm tôi bối rối quá."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜込む",
        "reading_kana": "〜こむ",
        "meaning_vi": "Vào sâu bên trong ~; tập trung làm kỹ/chìm sâu vào ~",
        "formation_rule": "Vます (bỏ ます) + 込む",
        "explanation_vi": "Động từ ghép chỉ hướng di chuyển vào bên trong (「飛び込む」「持ち込む」) hoặc mức độ trạng thái tiến triển sâu sắc/kéo dài (「話し込む」「黙り込む」).",
        "examples": [
            {
                "ja": "久しぶりの再会で、カフェで3時間も話し込んでしまった。",
                "vi": "Vì lâu ngày mới gặp lại nên chúng tôi đã mải mê trò chuyện suốt 3 tiếng ở quán cà phê."
            },
            {
                "ja": "自分の考えをノートに書き込んでおく。",
                "vi": "Ghi chép kỹ suy nghĩ của mình vào sổ tay."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜得る / 〜得ない",
        "reading_kana": "〜うる / 〜える / 〜えない",
        "meaning_vi": "Có thể xảy ra / không thể nào xảy ra",
        "formation_rule": "Vます (bỏ ます) + 得る（うる・える） / 得ない（えない）",
        "explanation_vi": "Chỉ khả năng khách quan một sự việc có thể phát sinh hay không ('có thể xảy ra', 'không thể tin được'). Chú ý dạng chia quá khứ dùng 「えなかった」.",
        "examples": [
            {
                "ja": "地震はいつ起きてもあり得ることなので、備えが必要だ。",
                "vi": "Động đất là chuyện có thể xảy ra bất cứ lúc nào nên cần phải phòng bị."
            },
            {
                "ja": "そんなことは常識的に考えてあり得ない。",
                "vi": "Xét theo lẽ thường thì chuyện như vậy không thể nào xảy ra được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かねる",
        "reading_kana": "〜かねる",
        "meaning_vi": "Khó lòng mà ~ (từ chối lịch sự vì không thể đáp ứng)",
        "formation_rule": "Vます (bỏ ます) + かねる",
        "explanation_vi": "Cách nói lịch sự trong công việc/dịch vụ để từ chối yêu cầu vì hoàn cảnh không cho phép dù bản thân rất muốn giúp.",
        "examples": [
            {
                "ja": "申し訳ありませんが、そのご要望にはお応えしかねます。",
                "vi": "Xin lỗi quý khách, chúng tôi khó lòng đáp ứng được yêu cầu đó ạ."
            },
            {
                "ja": "担当者不在のため、私ではお答えしかねます。",
                "vi": "Vì người phụ trách vắng mặt nên tôi không thể trả lời thay được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かねない",
        "reading_kana": "〜かねない",
        "meaning_vi": "Có nguy cơ ~, rất dễ dẫn đến hậu quả ~",
        "formation_rule": "Vます (bỏ ます) + かねない",
        "explanation_vi": "Lo ngại rằng nếu cứ tiếp tục tình trạng hiện tại thì rất có thể xảy ra một kết quả xấu, nguy hiểm.",
        "examples": [
            {
                "ja": "そんなにスピードを出すと、大きな事故を起こしかねないよ。",
                "vi": "Phóng nhanh như vậy thì rất dễ gây ra tai nạn lớn đấy."
            },
            {
                "ja": "無理をして働き続けると、体を壊しかねない。",
                "vi": "Nếu cứ làm việc quá sức như vậy thì có nguy cơ đổ bệnh đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ざるを得ない",
        "reading_kana": "〜ざるをえない",
        "meaning_vi": "Đành phải ~, bất đắc dĩ phải ~",
        "formation_rule": "Vない (bỏ ない) + ざるを得ない (ngoại lệ: する -> せざるを得ない)",
        "explanation_vi": "Tuy bản thân không hề muốn nhưng hoàn cảnh bắt buộc không còn lựa chọn nào khác nên đành phải làm. Văn phong hơi trang trọng.",
        "examples": [
            {
                "ja": "台風で交通が止まったので、出張を延期せざるを得なかった。",
                "vi": "Vì bão làm giao thông tê liệt nên tôi đành phải hoãn chuyến công tác."
            },
            {
                "ja": "ここまで証拠が揃っていては、彼の罪を認めざるを得ない。",
                "vi": "Bằng chứng đã đầy đủ thế này thì đành phải thừa nhận tội của anh ta thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ずにはいられない / 〜ないではいられない",
        "reading_kana": "〜ずにはいられない",
        "meaning_vi": "Không kìm được mà phải ~, không thể nhịn được ~",
        "formation_rule": "Vない (bỏ ない) + ずにはいられない (する -> せずにはいられない)",
        "explanation_vi": "Cảm xúc tự nhiên hoặc thói quen thôi thúc mạnh mẽ đến mức không thể ngăn bản thân làm việc đó.",
        "examples": [
            {
                "ja": "その映画の最後のシーンを見て、泣かずにはいられなかった。",
                "vi": "Xem cảnh cuối của bộ phim đó, tôi đã không kìm được nước mắt."
            },
            {
                "ja": "あんな面白い話を聞いたら、誰だって笑わずにはいられない。",
                "vi": "Nghe câu chuyện hài hước thế thì ai mà nhịn cười cho nổi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようにする",
        "reading_kana": "〜ようにする",
        "meaning_vi": "Cố gắng, chú ý để làm / không làm ~ (tạo thói quen)",
        "formation_rule": "Vる / Vない + ようにする",
        "explanation_vi": "Biểu thị sự nỗ lực có ý thức của bản thân để thực hiện hoặc tránh một hành động lặp đi lặp lại thành thói quen tốt.",
        "examples": [
            {
                "ja": "健康のために、毎日30分は歩くようにしています。",
                "vi": "Vì sức khỏe, tôi đang cố gắng duy trì đi bộ mỗi ngày 30 phút."
            },
            {
                "ja": "寝る前にはなるべくスマホを見ないようにしている。",
                "vi": "Trước khi đi ngủ tôi cố gắng hết sức không xem điện thoại."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようになる",
        "reading_kana": "〜ようになる",
        "meaning_vi": "Trở nên biết / có thể / bắt đầu ~ (sự biến đổi trạng thái)",
        "formation_rule": "Vる・Vられる・Vない + ようになる",
        "explanation_vi": "Diễn tả sự chuyển biến từ trạng thái trước kia chưa làm được (hoặc chưa có thói quen) sang trạng thái mới có thể làm được hoặc có thói quen đó.",
        "examples": [
            {
                "ja": "毎日練習したおかげで、漢字が読めるようになった。",
                "vi": "Nhờ luyện tập mỗi ngày nên tôi đã trở nên đọc được chữ Hán."
            },
            {
                "ja": "日本に来てから、よくコーヒーを飲むようになった。",
                "vi": "Từ sau khi sang Nhật, tôi bắt đầu hay uống cà phê."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことにする",
        "reading_kana": "〜ことにする",
        "meaning_vi": "Quyết định tự bản thân sẽ ~",
        "formation_rule": "Vる / Vない + ことにする",
        "explanation_vi": "Chỉ quyết định mang tính chủ quan của chính người nói/chủ thể hành động. 「〜ことにしている」 chỉ quy tắc/thói quen tự đặt ra cho bản thân.",
        "examples": [
            {
                "ja": "来年から大学院へ進学することにしました。",
                "vi": "Tôi đã quyết định từ năm sau sẽ học lên cao học."
            },
            {
                "ja": "健康のため、エレベーターを使わず階段で上ることにしている。",
                "vi": "Vì sức khỏe, tôi đặt nguyên tắc cho mình là không đi thang máy mà leo cầu thang bộ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことになる",
        "reading_kana": "〜ことになる",
        "meaning_vi": "Được quyết định là ~, dẫn đến việc ~ (quyết định khách quan/tập thể)",
        "formation_rule": "Vる / Vない + ことになる",
        "explanation_vi": "Diễn tả kết quả được quyết định bởi công ty, tập thể, quy định hoặc hoàn cảnh bên ngoài chứ không phải do ý muốn cá nhân đơn thuần.",
        "examples": [
            {
                "ja": "来月、大阪支店へ転勤することになりました。",
                "vi": "Tôi có quyết định chuyển công tác sang chi nhánh Osaka vào tháng sau."
            },
            {
                "ja": "会議の結果、新しい計画は中止することになった。",
                "vi": "Kết quả cuộc họp là kế hoạch mới sẽ bị dừng lại."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜べきだ / 〜べきではない",
        "reading_kana": "〜べきだ",
        "meaning_vi": "Nên ~, đáng lẽ phải ~ (trách nhiệm, bổn phận, lời khuyên)",
        "formation_rule": "Vる + べきだ (する -> するべき / すべき)",
        "explanation_vi": "Khuyên bảo hoặc khẳng định điều nên làm xét theo đạo lý, luật lệ hay trách nhiệm chung. Mạnh và mang tính nguyên tắc hơn 「〜たほうがいい」.",
        "examples": [
            {
                "ja": "学生のうちに、いろいろなことを経験しておくべきだ。",
                "vi": "Khi còn là sinh viên thì nên trải nghiệm nhiều điều khác nhau."
            },
            {
                "ja": "他人の悪口は陰でも言うべきではない。",
                "vi": "Không nên nói xấu người khác dù là sau lưng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜つもりだ",
        "reading_kana": "〜つもりだ",
        "meaning_vi": "Dự định sẽ ~; tưởng rằng mình đã ~",
        "formation_rule": "Vる・Vない + つもりだ (dự định) | Vた + つもりだ (tưởng như)",
        "explanation_vi": "Nêu ý định đã tính toán trước trong đầu. Khi đi với 「Vた」 hoặc danh từ mang nghĩa 'tự cho rằng mình là/đã ~ dù thực tế có thể không phải'.",
        "examples": [
            {
                "ja": "夏休みには北海道へ旅行するつもりです。",
                "vi": "Kỳ nghỉ hè tôi dự định sẽ đi du lịch Hokkaido."
            },
            {
                "ja": "ちゃんと説明したつもりだったが、相手に伝わっていなかった。",
                "vi": "Tôi cứ nghĩ mình đã giải thích rõ ràng rồi nhưng hóa ra đối phương vẫn chưa hiểu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようとする",
        "reading_kana": "〜ようとする",
        "meaning_vi": "Định làm ~, cố gắng làm ~; sắp sửa ~",
        "formation_rule": "Vよう (thể ý chí) + とする",
        "explanation_vi": "Chỉ hành động vừa chuẩn bị thực hiện hoặc nỗ lực cố gắng để thực hiện nhưng có thể chưa thành công.",
        "examples": [
            {
                "ja": "寝ようとしたところに、友達が訪ねてきた。",
                "vi": "Đúng lúc tôi vừa định đi ngủ thì bạn ghé chơi."
            },
            {
                "ja": "何度説明しても、彼は私の話を聞こうとしない。",
                "vi": "Dù giải thích bao nhiêu lần, anh ta cũng chẳng thèm nghe tôi nói."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てみる",
        "reading_kana": "〜てみる",
        "meaning_vi": "Thử làm ~ xem sao",
        "formation_rule": "Vて + みる",
        "explanation_vi": "Làm thử một việc gì đó để kiểm chứng kết quả hoặc trải nghiệm xem ra sao.",
        "examples": [
            {
                "ja": "日本の納豆はまだ食べたことがないので、一度食べてみたい。",
                "vi": "Tôi chưa ăn thử món natto Nhật bao giờ nên muốn ăn thử một lần."
            },
            {
                "ja": "分からないことがあったら、先生に聞いてみてください。",
                "vi": "Nếu có chỗ nào chưa hiểu thì hãy thử hỏi thầy xem sao."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てしまう",
        "reading_kana": "〜てしまう",
        "meaning_vi": "Làm xong hoàn toàn ~; lỡ làm mất ~ (tiếc nuối)",
        "formation_rule": "Vて + しまう (khẩu ngữ: 〜ちゃう / 〜じゃう)",
        "explanation_vi": "Hai sắc thái cốt lõi: (1) hoàn tất triệt để một hành động; (2) cảm xúc tiếc nuối, lúng túng khi việc ngoài ý muốn xảy ra.",
        "examples": [
            {
                "ja": "宿題を全部やってしまったので、あとは遊ぶだけだ。",
                "vi": "Tôi đã làm xong sạch bài tập rồi, giờ chỉ việc chơi thôi."
            },
            {
                "ja": "大事な傘を電車の中に忘れてしまった。",
                "vi": "Tôi lỡ để quên mất chiếc ô quan trọng trên tàu điện rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ておく",
        "reading_kana": "〜ておく",
        "meaning_vi": "Làm sẵn ~ trước để chuẩn bị; cứ để nguyên như vậy",
        "formation_rule": "Vて + おく (khẩu ngữ: 〜とく)",
        "explanation_vi": "Làm trước một việc nhằm chuẩn bị cho sự kiện tiếp theo, hoặc giữ nguyên trạng thái một vật để tiện dùng tiếp.",
        "examples": [
            {
                "ja": "会議の前に、資料を人数分コピーしておいてください。",
                "vi": "Trước cuộc họp, hãy photo sẵn tài liệu đủ số lượng người tham dự nhé."
            },
            {
                "ja": "次の人がすぐ使えるように、電気はつけておきましょう。",
                "vi": "Hãy cứ để nguyên đèn sáng để người tiếp theo dùng luôn được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てある",
        "reading_kana": "〜てある",
        "meaning_vi": "Đã được làm sẵn và hiện vẫn giữ trạng thái đó",
        "formation_rule": "Nが + Tha động từ Vて + ある",
        "explanation_vi": "Miêu tả kết quả hiện tại của một hành động có chủ đích do ai đó đã chuẩn bị sẵn từ trước.",
        "examples": [
            {
                "ja": "テーブルの上に美味しい料理がたくさん並べてある。",
                "vi": "Trên bàn đã được bày sẵn rất nhiều món ăn ngon."
            },
            {
                "ja": "ホテルの予約はもうしてあるので、安心してください。",
                "vi": "Khách sạn đã được đặt trước rồi nên bạn cứ yên tâm nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ていく / 〜てくる",
        "reading_kana": "〜ていく / 〜てくる",
        "meaning_vi": "Tiếp tục biến đổi về tương lai (〜ていく); biến đổi từ quá khứ đến nay (〜てくる)",
        "formation_rule": "Vて + いく / くる",
        "explanation_vi": "Ngoài nghĩa không gian (đi làm rồi về), còn chỉ dòng chảy thời gian: 「〜てきた」 là xu hướng kéo dài từ quá khứ đến hiện tại; 「〜ていく」 là xu hướng tiếp diễn từ hiện tại về tương lai.",
        "examples": [
            {
                "ja": "これからも日本語の勉強を続けていきたいです。",
                "vi": "Từ nay về sau tôi cũng muốn tiếp tục việc học tiếng Nhật."
            },
            {
                "ja": "最近、日本語のニュースが少しずつわかるようになってきた。",
                "vi": "Gần đây tôi đã bắt đầu dần dần hiểu được tin tức tiếng Nhật rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものだ",
        "reading_kana": "〜ものだ",
        "meaning_vi": "Đương nhiên là ~ (chân lý); hồi xưa thường hay ~; thật là ~ (cảm thán)",
        "formation_rule": "Vる・Vない / Aい / Aなな + ものだ | Vた + ものだ (hồi ức)",
        "explanation_vi": "Có 4 nghĩa quan trọng ở N3: (1) lẽ thường/đạo lý ('ai chẳng có lúc sai'); (2) cảm thán ('thời gian trôi nhanh thật'); (3) hồi tưởng thói quen quá khứ với Vた ('hồi nhỏ hay ra sông chơi'); (4) lời khuyên nhẹ.",
        "examples": [
            {
                "ja": "子どものころ、よくこの川で泳いだものだ。",
                "vi": "Hồi còn nhỏ, tôi thường hay bơi ở con sông này lắm."
            },
            {
                "ja": "失敗から多くを学ぶものだから、落ち込まないで。",
                "vi": "Con người ta vốn học được nhiều điều từ thất bại nên đừng buồn nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものではない",
        "reading_kana": "〜ものではない",
        "meaning_vi": "Không nên làm ~ (lẽ thường, đạo đức)",
        "formation_rule": "Vる + ものではない",
        "explanation_vi": "Khuyên răn chung về chuẩn mực ứng xử xã hội rằng không nên hành xử như vậy.",
        "examples": [
            {
                "ja": "人の失敗を笑うものではありませんよ。",
                "vi": "Không nên cười nhạo thất bại của người khác đâu nhé."
            },
            {
                "ja": "お金で友達との信頼を買えるものではない。",
                "vi": "Niềm tin với bạn bè không phải thứ có thể mua được bằng tiền."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことだ",
        "reading_kana": "〜ことだ",
        "meaning_vi": "Điều quan trọng/tốt nhất là nên ~ (khuyên nhủ)",
        "formation_rule": "Vる / Vない + ことだ",
        "explanation_vi": "Đưa ra lời khuyên hoặc chỉ dẫn phương pháp tốt nhất để đạt được mục tiêu hoặc giải quyết vấn đề.",
        "examples": [
            {
                "ja": "早く治したかったら、薬を飲んでよく寝ることだ。",
                "vi": "Nếu muốn mau khỏi bệnh thì tốt nhất là uống thuốc rồi ngủ thật kỹ."
            },
            {
                "ja": "テストで失敗しないためには、焦らないことだ。",
                "vi": "Để không làm hỏng bài thi thì điều quan trọng là đừng nóng vội."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことはない",
        "reading_kana": "〜ことはない",
        "meaning_vi": "Không cần thiết phải ~ đâu",
        "formation_rule": "Vる + ことはない",
        "explanation_vi": "An ủi hoặc khuyên bảo đối phương rằng không cần phải lo lắng hay làm hành động đó.",
        "examples": [
            {
                "ja": "私が手伝うから、そんなに心配することはないよ。",
                "vi": "Có mình giúp rồi nên cậu không cần phải lo lắng đến thế đâu."
            },
            {
                "ja": "まだ時間があるから、そんなに急ぐことはありません。",
                "vi": "Vẫn còn thời gian nên không việc gì phải vội thế đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことになっている",
        "reading_kana": "〜ことになっている",
        "meaning_vi": "Theo quy định/lịch trình thì là ~",
        "formation_rule": "Vる / Vない + ことになっている",
        "explanation_vi": "Diễn tả quy tắc, luật lệ, phong tục hoặc kế hoạch đã được định sẵn từ trước.",
        "examples": [
            {
                "ja": "この寮では、夜11時以降は静かにすることになっている。",
                "vi": "Ở ký túc xá này, theo quy định sau 11 giờ đêm phải giữ yên lặng."
            },
            {
                "ja": "来週の金曜日に新しい部長が来ることになっている。",
                "vi": "Theo lịch thì thứ Sáu tuần sau trưởng phòng mới sẽ đến."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことがある / 〜こともある",
        "reading_kana": "〜ことがある",
        "meaning_vi": "Đôi khi cũng có lúc ~",
        "formation_rule": "Vる / Vない + ことがある",
        "explanation_vi": "Khi đi với Vる/Vない (khác với Vたことがある là kinh nghiệm), diễn tả một việc thỉnh thoảng, đôi khi xảy ra chứ không phải lúc nào cũng thế.",
        "examples": [
            {
                "ja": "普段は自炊するが、忙しいときはコンビニで買うこともある。",
                "vi": "Bình thường tôi tự nấu nhưng lúc bận đôi khi cũng mua ở cửa hàng tiện lợi."
            },
            {
                "ja": "どんなに注意していても、ミスをすることがある。",
                "vi": "Dù có cẩn thận đến đâu thì đôi khi vẫn có lúc mắc lỗi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜っけ",
        "reading_kana": "〜っけ",
        "meaning_vi": "Hình như là ~ nhỉ? (tự hỏi hoặc hỏi xác nhận lại điều từng biết)",
        "formation_rule": "Thể thông thường (Vた・Aかった・Nだった) + っけ",
        "explanation_vi": "Trợ từ cuối câu trong hội thoại thân mật dùng khi muốn nhớ lại hoặc hỏi xác nhận một thông tin cũ đã quên.",
        "examples": [
            {
                "ja": "明日の会議、何時からでしたっけ。",
                "vi": "Cuộc họp ngày mai bắt đầu từ mấy giờ ấy nhỉ?"
            },
            {
                "ja": "そういえば、来週はテストがあるんだっけ。",
                "vi": "Nói mới nhớ, tuần sau có bài kiểm tra phải không nhỉ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かしら",
        "reading_kana": "〜かしら",
        "meaning_vi": "Không biết có ~ không nhỉ? (thường dùng bởi nữ giới, băn khoăn)",
        "formation_rule": "Thể thông thường (Aな・N) + かしら",
        "explanation_vi": "Tương đương với 「〜かな」 nhưng mềm mại hơn, dùng để tự hỏi bản thân hoặc nhờ đối phương một cách nhẹ nhàng.",
        "examples": [
            {
                "ja": "今日は午後から雨が降るかしら。",
                "vi": "Không biết từ chiều nay trời có mưa không nhỉ?"
            },
            {
                "ja": "この服、私に似合うかしら。",
                "vi": "Bộ đồ này không biết có hợp với mình không nhỉ?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かな",
        "reading_kana": "〜かな",
        "meaning_vi": "Không biết ~ nhỉ; giá mà ~",
        "formation_rule": "Thể thông thường (Aな・N) + かな",
        "explanation_vi": "Dùng trong văn nói thân mật để bộc lộ sự suy nghĩ phân vân hoặc hy vọng nhẹ nhàng ('không biết anh ấy có đến không nhỉ').",
        "examples": [
            {
                "ja": "明日の遠足、晴れるといいなあ。雨が降らないかな。",
                "vi": "Buổi dã ngoại ngày mai trời nắng thì thích nhỉ. Mong là không mưa."
            },
            {
                "ja": "ちょっと手伝ってもらえるかな。",
                "vi": "Nhờ cậu giúp một chút có được không nhỉ?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜もの / 〜もん",
        "reading_kana": "〜もの / 〜もん",
        "meaning_vi": "Tại vì ~ mà! (nêu lý do mang tính nũng nịu, biện minh)",
        "formation_rule": "Thể thông thường + もの / もん",
        "explanation_vi": "Đặt ở cuối câu trong hội thoại thân mật để giải thích lý do mang chút hờn dỗi hoặc biện bạch.",
        "examples": [
            {
                "ja": "だって、どうしても欲しかったんだもん。",
                "vi": "Tại vì tớ thích cái đó quá mức mà!"
            },
            {
                "ja": "そんなこと言われたって、知らないもの。",
                "vi": "Dù có bị nói thế thì tớ cũng có biết đâu cơ chứ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というより",
        "reading_kana": "〜というより",
        "meaning_vi": "Nói là ~ thì đúng hơn là ~",
        "formation_rule": "Thể thông thường (Aな・N) + というより",
        "explanation_vi": "Khi miêu tả một đối tượng có nét giống A nhưng người nói cho rằng dùng cách diễn đạt B sẽ chính xác và phù hợp hơn.",
        "examples": [
            {
                "ja": "彼は先生というより、優しいお兄さんのような存在だ。",
                "vi": "Nói anh ấy giống một người anh trai hiền lành thì đúng hơn là thầy giáo."
            },
            {
                "ja": "今日は寒いというより、肌寒いという感じだ。",
                "vi": "Hôm nay nói là se lạnh thì đúng hơn là rét."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜といえば",
        "reading_kana": "〜といえば",
        "meaning_vi": "Nhắc đến ~ thì mới nhớ / nghĩ ngay đến ~",
        "formation_rule": "N / Thể thông thường + といえば",
        "explanation_vi": "Dùng để chuyển tiếp mạch chuyện dựa trên từ khóa vừa được nhắc tới, hoặc nêu hình ảnh tiêu biểu gắn liền với chủ đề đó.",
        "examples": [
            {
                "ja": "京都といえば、古いお寺や神社がたくさんあることで有名だ。",
                "vi": "Nhắc đến Kyoto thì nổi tiếng với rất nhiều chùa chiền và đền thờ cổ kính."
            },
            {
                "ja": "夏といえば、やはりスイカと花火ですね。",
                "vi": "Nói đến mùa hè thì đúng là phải nhắc dưa hấu và pháo hoa rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というのは / 〜とは",
        "reading_kana": "〜というのは / 〜とは",
        "meaning_vi": "Cái gọi là ~ có nghĩa là ~ (định nghĩa, giải thích)",
        "formation_rule": "N / Câu trích dẫn + というのは / とは",
        "explanation_vi": "Dùng để giải thích ý nghĩa của một từ vựng, khái niệm hoặc nhắc lại lời người khác vừa nói để hỏi rõ nguyên nhân.",
        "examples": [
            {
                "ja": "「おもてなし」というのは、心を込めて客を迎えることだ。",
                "vi": "'Omotenashi' có nghĩa là đón tiếp khách bằng cả tấm lòng."
            },
            {
                "ja": "明日来られないとは、どういうことですか。",
                "vi": "Nói rằng ngày mai không đến được là có ý gì vậy?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜といってもいい",
        "reading_kana": "〜といってもいい",
        "meaning_vi": "Có thể nói rằng ~ (cũng không quá lời)",
        "formation_rule": "Thể thông thường (Aな・N) + といってもいい",
        "explanation_vi": "Dùng để đưa ra nhận định mạnh mẽ hoặc đánh giá khái quát gần như chắc chắn.",
        "examples": [
            {
                "ja": "この辞書は日本語学習者にとって必需品といってもいい。",
                "vi": "Có thể nói cuốn từ điển này là vật bất ly thân đối với người học tiếng Nhật."
            },
            {
                "ja": "準備はもう9割終わったといってもいいでしょう。",
                "vi": "Có lẽ có thể nói khâu chuẩn bị đã hoàn thành 90% rồi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とおり（に） / 〜どおり（に）",
        "reading_kana": "〜とおりに / 〜どおりに",
        "meaning_vi": "Đúng y như ~ (làm theo hoặc diễn ra đúng như dự đoán)",
        "formation_rule": "Vる・Vた / Nの + とおり（に） | N + どおり（に）",
        "explanation_vi": "Diễn tả hành động làm theo đúng mẫu, chỉ dẫn hoặc sự việc diễn biến đúng như dự kiến, kế hoạch.",
        "examples": [
            {
                "ja": "私が言ったとおりに、もう一度やってみてください。",
                "vi": "Hãy thử làm lại một lần nữa đúng như những gì tôi đã nói."
            },
            {
                "ja": "すべて計画どおりに進んでいて安心した。",
                "vi": "Mọi thứ đều đang tiến triển đúng như kế hoạch nên tôi thấy yên tâm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜代わりに",
        "reading_kana": "〜かわりに",
        "meaning_vi": "Thay cho ~; bù lại thì ~",
        "formation_rule": "Vる / Nの + 代わりに | Thể thông thường (Aなな) + 代わりに",
        "explanation_vi": "Hai nghĩa chính: (1) một người/vật làm thay thế cho người/vật khác; (2) sự bù trừ giữa mặt tích cực và mặt hạn chế ('bù lại việc A thì có mặt B').",
        "examples": [
            {
                "ja": "病気の部長の代わりに、私が会議に出席します。",
                "vi": "Thay mặt cho trưởng phòng đang bị ốm, tôi sẽ tham dự cuộc họp."
            },
            {
                "ja": "この部屋は駅に近い代わりに、家賃が少し高い。",
                "vi": "Căn phòng này gần ga nhưng bù lại tiền thuê nhà hơi cao một chút."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ごとに",
        "reading_kana": "〜ごとに",
        "meaning_vi": "Cứ mỗi ~ (lại lặp lại một lần); từng ~ một",
        "formation_rule": "Vる / N + ごとに",
        "explanation_vi": "Chỉ chu kỳ đều đặn ('cứ mỗi 15 phút', 'mỗi năm một lần') hoặc phân loại theo từng đơn vị ('mỗi lớp', 'mỗi người').",
        "examples": [
            {
                "ja": "この電車は10分ごとに発車します。",
                "vi": "Chuyến tàu này cứ mỗi 10 phút lại xuất phát một chuyến."
            },
            {
                "ja": "季節ごとに美しい花を楽しむことができる。",
                "vi": "Có thể thưởng thức những loài hoa đẹp theo từng mùa."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜おきに",
        "reading_kana": "〜おきに",
        "meaning_vi": "Cách đều mỗi ~ (khoảng cách giữa 2 lần)",
        "formation_rule": "Số từ + 量詞 + おきに",
        "explanation_vi": "Chỉ khoảng cách đều đặn về thời gian hoặc không gian ('cách 1 ngày', 'cứ cách 5 mét trồng một cây'). Lưu ý: 「一日おきに」 = cách nhật (làm ngày 1, nghỉ ngày 2, làm ngày 3).",
        "examples": [
            {
                "ja": "一日おきに病院へ通っています。",
                "vi": "Cách một ngày tôi lại đến bệnh viện một lần."
            },
            {
                "ja": "道に沿って10メートルおきに木が植えられている。",
                "vi": "Dọc theo con đường cứ cách 10 mét lại có trồng một cái cây."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜こそ",
        "reading_kana": "〜こそ",
        "meaning_vi": "Chính là ~ (nhấn mạnh đặc biệt)",
        "formation_rule": "N / Trợ từ + こそ",
        "explanation_vi": "Nhấn mạnh danh từ đứng trước để khẳng định đối tượng đó là đúng nhất, quan trọng nhất (như 「今年こそ」「こちらこそ」).",
        "examples": [
            {
                "ja": "今年こそ、絶対にJLPTのN3に合格したい。",
                "vi": "Chính năm nay tôi nhất định muốn thi đỗ JLPT N3."
            },
            {
                "ja": "こちらこそ、いつもお世話になっております。",
                "vi": "Chính tôi mới là người luôn được anh giúp đỡ ạ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜さえ",
        "reading_kana": "〜さえ",
        "meaning_vi": "Ngay cả ~ cũng (lấy ví dụ cực đoan)",
        "formation_rule": "N (+ trợ từ) + さえ | Vて + さえ",
        "explanation_vi": "Đưa ra một ví dụ ở mức cơ bản nhất hoặc không ngờ tới nhất để cho thấy các trường hợp khác đương nhiên cũng như vậy.",
        "examples": [
            {
                "ja": "忙しすぎて、昼ご飯を食べる時間さえない。",
                "vi": "Bận đến mức ngay cả thời gian ăn trưa cũng không có."
            },
            {
                "ja": "こんな簡単な漢字は、子どもでさえ読める。",
                "vi": "Chữ Hán đơn giản thế này thì ngay cả trẻ con cũng đọc được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜すら",
        "reading_kana": "〜すら",
        "meaning_vi": "Thậm chí ngay cả ~ cũng (văn viết, trang trọng hơn さえ)",
        "formation_rule": "N (+ trợ từ) + すら",
        "explanation_vi": "Mang sắc thái nhấn mạnh cao hơn 「さえ」, thường dùng trong văn viết hoặc câu mang ý tiêu cực/kinh ngạc.",
        "examples": [
            {
                "ja": "体調が悪くて、水を飲むことすらつらい。",
                "vi": "Người mệt quá nên thậm chí việc uống nước cũng thấy khổ sở."
            },
            {
                "ja": "自分の名前すら書けない子どもがいた。",
                "vi": "Có đứa trẻ thậm chí ngay cả tên của mình cũng chưa viết nổi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てたまらない",
        "reading_kana": "〜てたまらない",
        "meaning_vi": "~ không chịu nổi, vô cùng ~ (cảm xúc/cảm giác cơ thể)",
        "formation_rule": "Vて / Aくて / Aなで + たまらない",
        "explanation_vi": "Diễn tả cảm xúc hay cảm giác cơ thể (buồn ngủ, nhớ nhà, đau, ngứa, vui) mạnh mẽ đến mức không thể kìm nén nổi.",
        "examples": [
            {
                "ja": "国にいる家族に会いたくてたまらない。",
                "vi": "Tôi nhớ và muốn gặp gia đình ở quê nhà không chịu nổi."
            },
            {
                "ja": "暑くてたまらないので、エアコンをつけよう。",
                "vi": "Nóng không chịu nổi nên bật điều hòa lên thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てしかたがない / 〜てしょうがない",
        "reading_kana": "〜てしかたがない",
        "meaning_vi": "Vô cùng ~, chẳng biết làm sao được",
        "formation_rule": "Vて / Aくて / Aなで + しかたがない / しょうがない",
        "explanation_vi": "Tương tự 「てたまらない」, nhấn mạnh cảm xúc tự nhiên dâng lên mà bản thân không kiểm soát được. 「しょうがない」 dùng nhiều trong hội thoại.",
        "examples": [
            {
                "ja": "試験の結果が気になってしかたがない。",
                "vi": "Tôi cứ bồn chồn lo lắng về kết quả kỳ thi không yên được."
            },
            {
                "ja": "一人でいると、寂しくてしょうがない。",
                "vi": "Cứ ở một mình là lại thấy cô đơn không chịu nổi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てならない",
        "reading_kana": "〜てならない",
        "meaning_vi": "Cảm thấy vô cùng ~ (tự nhiên nảy sinh trong lòng)",
        "formation_rule": "Vて / Aくて / Aなで + ならない",
        "explanation_vi": "Trang trọng hơn 「てしかたがない」, dùng cho cảm giác tâm lý tự nhiên như tiếc nuối, lo âu, biết ơn, cảm động.",
        "examples": [
            {
                "ja": "合格できたのが夢のようで、嬉しくてならない。",
                "vi": "Việc thi đỗ giống như một giấc mơ vậy, tôi vui sướng vô cùng."
            },
            {
                "ja": "彼の将来が心配でならない。",
                "vi": "Tôi không khỏi lo lắng cho tương lai của cậu ấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てはいられない",
        "reading_kana": "〜てはいられない",
        "meaning_vi": "Không thể cứ ngồi yên mà ~ mãi được nữa",
        "formation_rule": "Vて + はいられない (văn nói: 〜てられない)",
        "explanation_vi": "Nhận thấy tình huống khẩn cấp nên không thể tiếp tục trạng thái hiện tại mà phải lập tức hành động.",
        "examples": [
            {
                "ja": "もうすぐ試験なのに、遊んでばかりはいられない。",
                "vi": "Sắp thi đến nơi rồi nên không thể cứ mải chơi mãi được nữa."
            },
            {
                "ja": "いつまでも悲しんでばかりはいられない。",
                "vi": "Không thể cứ buồn bã mãi thế này được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ないことはない",
        "reading_kana": "〜ないことはない",
        "meaning_vi": "Không phải là không thể / không hẳn là không ~",
        "formation_rule": "Vない / Aくない / Aなでない + ことはない",
        "explanation_vi": "Phủ định kép mang nghĩa khẳng định dè dặt: tuy không dễ hay không nhiều nhưng vẫn có khả năng hoặc có phần đúng.",
        "examples": [
            {
                "ja": "お酒を飲めないことはないが、あまり好きではない。",
                "vi": "Không phải là tôi không uống được rượu, nhưng không thích lắm."
            },
            {
                "ja": "今から頑張れば、間に合わないこともない。",
                "vi": "Nếu cố gắng từ bây giờ thì cũng không hẳn là không kịp đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜めったに〜ない",
        "reading_kana": "〜めったに〜ない",
        "meaning_vi": "Hiếm khi ~, hầu như không bao giờ ~",
        "formation_rule": "めったに + Vない / Aくない",
        "explanation_vi": "Phó từ luôn đi kèm dạng phủ định để chỉ tần suất cực kỳ hiếm hoi.",
        "examples": [
            {
                "ja": "この辺りでは、冬でも雪が降ることはめったにない。",
                "vi": "Ở vùng này thì ngay cả vào mùa đông cũng hiếm khi có tuyết rơi."
            },
            {
                "ja": "仕事が忙しくて、家族と外食することはめったにない。",
                "vi": "Công việc bận rộn nên tôi hiếm khi đi ăn ngoài cùng gia đình."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ほど〜はない",
        "reading_kana": "〜ほど〜はない",
        "meaning_vi": "Không có gì ~ bằng ~ (so sánh nhất)",
        "formation_rule": "N + ほど + A / V + N + はない",
        "explanation_vi": "Cách diễn đạt so sánh bậc nhất bằng cách phủ định tất cả đối tượng khác ngang bằng với N.",
        "examples": [
            {
                "ja": "健康ほど大切なものはない。",
                "vi": "Không có thứ gì quý giá bằng sức khỏe."
            },
            {
                "ja": "自分の部屋ほど落ち着く場所はない。",
                "vi": "Không có nơi nào thấy thoải mái bằng căn phòng của chính mình."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にしても / 〜にしろ",
        "reading_kana": "〜にしても / 〜にしろ",
        "meaning_vi": "Cho dù là ~ đi nữa thì vẫn ~; dù A hay B thì cũng ~",
        "formation_rule": "Thể thông thường (Aな・N) + にしても / にしろ",
        "explanation_vi": "Thừa nhận giả định hoặc liệt kê hai khả năng đối lập để khẳng định điều ở vế sau vẫn đúng trong cả hai trường hợp.",
        "examples": [
            {
                "ja": "忙しいにしても、連絡くらいはするべきだ。",
                "vi": "Cho dù có bận đi nữa thì ít nhất cũng nên liên lạc một tiếng."
            },
            {
                "ja": "行くにしろ行かないにしろ、早めに返事をください。",
                "vi": "Dù đi hay không đi thì hãy trả lời tôi sớm nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にしろ〜にしろ / 〜にしても〜にしても",
        "reading_kana": "〜にしろ〜にしろ",
        "meaning_vi": "Dù là A hay là B đi nữa thì cũng đều ~",
        "formation_rule": "N1 / V1る + にしろ + N2 / V2る + にしろ",
        "explanation_vi": "Đặt hai phương án song song hoặc trái ngược nhau để nhấn mạnh kết quả chung không thay đổi.",
        "examples": [
            {
                "ja": "犬にしろ猫にしろ、ペットを飼うのは責任が重い。",
                "vi": "Dù là chó hay mèo đi nữa, việc nuôi thú cưng đều đòi hỏi trách nhiệm lớn."
            },
            {
                "ja": "電車に乗るにしてもバスに乗るにしても、駅まで歩く必要がある。",
                "vi": "Dù đi tàu hay đi xe buýt thì cũng đều phải đi bộ ra ga."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜といっても過言ではない",
        "reading_kana": "〜といってもかごんではない",
        "meaning_vi": "Nói là ~ cũng không hề quá lời",
        "formation_rule": "Thể thông thường + といっても過言ではない",
        "explanation_vi": "Cấu trúc trang trọng dùng trong bài viết hoặc thuyết trình để nhấn mạnh tính chính xác cao của nhận định.",
        "examples": [
            {
                "ja": "この技術が現代の生活を変えたといっても過言ではない。",
                "vi": "Nói rằng công nghệ này đã thay đổi cuộc sống hiện đại cũng không hề quá lời."
            },
            {
                "ja": "彼はチームの中心人物だといっても過言ではない。",
                "vi": "Nói anh ấy là nhân vật trung tâm của cả đội cũng không quá chút nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というものでもない",
        "reading_kana": "〜というものでもない",
        "meaning_vi": "Không hẳn là cứ thế đâu (phản bác nhẹ định kiến)",
        "formation_rule": "Thể thông thường + というものでもない",
        "explanation_vi": "Dùng để nói rằng sự việc không đơn giản hoặc máy móc như người ta thường nghĩ.",
        "examples": [
            {
                "ja": "高ければいいというものでもない。",
                "vi": "Không phải cứ đắt tiền là tốt đâu."
            },
            {
                "ja": "時間が経てばすべて解決するというものでもないだろう。",
                "vi": "Chẳng phải cứ thời gian trôi qua là mọi chuyện sẽ tự giải quyết đâu nhỉ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とか",
        "reading_kana": "〜とか",
        "meaning_vi": "Nghe nói là ~ (tin đồn chưa chắc chắn); chẳng hạn như A, B",
        "formation_rule": "Thể thông thường + とか",
        "explanation_vi": "Ở cuối câu mang nghĩa truyền đạt tin đồn chưa kiểm chứng kỹ ('nghe bảo thế'). Ở giữa câu dùng liệt kê ví dụ ('như là A, B...').",
        "examples": [
            {
                "ja": "田中さんは来月結婚するとか聞きましたよ。",
                "vi": "Tôi nghe phong phanh là tháng sau anh Tanaka sẽ kết hôn đấy."
            },
            {
                "ja": "休みの日は本を読むとか映画を見るとかして過ごします。",
                "vi": "Ngày nghỉ tôi thường làm những việc như đọc sách hay xem phim."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たらいい / 〜といい",
        "reading_kana": "〜たらいい / 〜といい",
        "meaning_vi": "Nếu ~ thì tốt biết mấy; nên làm ~ thì hơn",
        "formation_rule": "Vたら / Vば + いい | Vる / Vない + といい",
        "explanation_vi": "Biểu thị lời khuyên ('nên làm thế này thì tốt') hoặc lời chúc, mong ước ('nếu trời nắng thì tốt quá').",
        "examples": [
            {
                "ja": "分からないときは、遠慮なく質問したらいいですよ。",
                "vi": "Lúc không hiểu thì bạn cứ hỏi đừng ngại nhé."
            },
            {
                "ja": "明日の面接、うまくいくといいですね。",
                "vi": "Buổi phỏng vấn ngày mai suôn sẻ thì tốt quá nhỉ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ばよかった / 〜たらよかった",
        "reading_kana": "〜ばよかった",
        "meaning_vi": "Giá mà lúc đó đã ~ thì tốt biết mấy (hối tiếc)",
        "formation_rule": "Vば・Vなかったら + よかった",
        "explanation_vi": "Bộc lộ sự hối hận, tiếc nuối về một việc đã làm hoặc đã không làm trong quá khứ.",
        "examples": [
            {
                "ja": "雨が降りそうだから、傘を持ってくればよかった。",
                "vi": "Trời sắp mưa rồi, giá mà lúc nãy mang theo ô thì tốt biết mấy."
            },
            {
                "ja": "あんなひどいことを言わなければよかったと後悔している。",
                "vi": "Tôi đang hối hận vì giá mà lúc đó không nói những lời tệ hại như thế."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ように（目的）",
        "reading_kana": "〜ように",
        "meaning_vi": "Để cho ~ (mục đích kết hợp động từ không mang ý chí/khả năng)",
        "formation_rule": "Vる (khả năng/tự động từ) / Vない + ように",
        "explanation_vi": "Khác với 「ために」 (chủ ngữ 2 vế giống nhau và dùng ý chí), 「ように」 dùng với động từ khả năng, tự động từ hoặc phủ định để chỉ mục tiêu hướng tới.",
        "examples": [
            {
                "ja": "後ろの人にも聞こえるように、大きな声で話した。",
                "vi": "Tôi đã nói to để người ngồi phía sau cũng nghe thấy được."
            },
            {
                "ja": "風邪をひかないように、毎日うがいをしている。",
                "vi": "Để không bị cảm, ngày nào tôi cũng súc họng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ように（依頼・伝言）",
        "reading_kana": "〜ように",
        "meaning_vi": "Nhắn lại / yêu cầu hãy làm ~",
        "formation_rule": "Vる / Vない + ように + 言う・伝える・注意する",
        "explanation_vi": "Chuyển lời nhắn nhủ, mệnh lệnh, cảnh báo hoặc yêu cầu của ai đó thành câu gián tiếp.",
        "examples": [
            {
                "ja": "医者に毎日薬を飲むように言われた。",
                "vi": "Tôi được bác sĩ dặn là phải uống thuốc mỗi ngày."
            },
            {
                "ja": "田中さんに会議室へ来るように伝えてください。",
                "vi": "Hãy nhắn với anh Tanaka đến phòng họp giúp tôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ように（願望）",
        "reading_kana": "〜ように",
        "meaning_vi": "Cầu mong sao cho ~",
        "formation_rule": "Vる (khả năng/tự động từ) / Vない + ように",
        "explanation_vi": "Dùng ở cuối câu để viết điều ước trên thẻ Ema hoặc cầu nguyện chân thành.",
        "examples": [
            {
                "ja": "家族みんながいつまでも健康でいられますように。",
                "vi": "Cầu mong cả gia đình lúc nào cũng được khỏe mạnh."
            },
            {
                "ja": "志望校に無事合格できますように。",
                "vi": "Mong sao có thể thi đỗ vào trường nguyện vọng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ないことには",
        "reading_kana": "〜ないことには",
        "meaning_vi": "Nếu không làm ~ thì (chẳng thể nào làm được vế sau)",
        "formation_rule": "Vない / Aくない / Aなでない + ことには",
        "explanation_vi": "Đưa ra điều kiện bắt buộc ở dạng phủ định: nếu thiếu bước này thì kết quả phía sau chắc chắn không thể xảy ra.",
        "examples": [
            {
                "ja": "実際に話してみないことには、相手のことはわからない。",
                "vi": "Nếu không thử nói chuyện trực tiếp thì không thể hiểu được đối phương đâu."
            },
            {
                "ja": "お金がないことには、新しい事業も始められない。",
                "vi": "Nếu không có tiền thì cũng không thể bắt đầu việc kinh doanh mới được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことから〜に至るまで",
        "reading_kana": "〜から〜にいたるまで",
        "meaning_vi": "Từ ~ cho đến tận ~ (bao quát phạm vi rộng)",
        "formation_rule": "N1 + から + N2 + に至るまで",
        "explanation_vi": "Liệt kê phạm vi bao gồm từ những việc nhỏ nhất/đầu tiên cho đến những việc lớn nhất/cuối cùng.",
        "examples": [
            {
                "ja": "彼は料理から掃除に至るまで、家事全般が得意だ。",
                "vi": "Anh ấy giỏi toàn bộ việc nhà từ nấu ăn cho đến dọn dẹp."
            },
            {
                "ja": "この店では文房具から家具に至るまで何でも揃う。",
                "vi": "Ở cửa hàng này cái gì cũng có, từ văn phòng phẩm đến đồ nội thất."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てすむ / 〜ですむ",
        "reading_kana": "〜てすむ",
        "meaning_vi": "Chỉ cần ~ là giải quyết xong / nhẹ nhàng hơn dự tính",
        "formation_rule": "Vて / Nで + すむ",
        "explanation_vi": "Diễn tả mức độ thiệt hại hoặc công sức bỏ ra ít hơn lo ngại ('chỉ bị xước nhẹ là may rồi', 'xin lỗi là xong').",
        "examples": [
            {
                "ja": "大きな事故にならず、軽いけがですんで本当によかった。",
                "vi": "Không thành tai nạn lớn mà chỉ bị thương nhẹ thế là may quá rồi."
            },
            {
                "ja": "謝るだけですむ問題ではないと思う。",
                "vi": "Tôi nghĩ đây không phải là chuyện chỉ xin lỗi là xong đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜上（に）",
        "reading_kana": "〜うえ（に）",
        "meaning_vi": "Hơn thế nữa, đã ~ lại còn ~",
        "formation_rule": "Thể thông thường (Aなな・Nの) + 上（に）",
        "explanation_vi": "Cộng dồn thêm một tính chất hay sự việc cùng chiều (cả hai đều tốt hoặc cả hai đều xấu) để nhấn mạnh.",
        "examples": [
            {
                "ja": "この部屋は日当たりがいい上に、家賃も安い。",
                "vi": "Căn phòng này đã nhiều nắng lại còn rẻ tiền thuê nữa."
            },
            {
                "ja": "財布を落とした上に、携帯の電池も切れてしまった。",
                "vi": "Đã đánh rơi mất ví lại còn hết sạch pin điện thoại nữa chứ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜上で",
        "reading_kana": "〜うえで",
        "meaning_vi": "Sau khi làm ~ (rồi mới làm tiếp); xét trên phương diện ~",
        "formation_rule": "Vた / Nの + 上で (sau khi) | Vる / Nの + 上で (trong khi/xét về mặt)",
        "explanation_vi": "Với Vた nghĩa là thực hiện bước A làm nền tảng rồi mới làm bước B; với Vる/N nghĩa là 'trong quá trình ~ / xét về khía cạnh ~'.",
        "examples": [
            {
                "ja": "よく考えた上で、お返事させていただきます。",
                "vi": "Sau khi suy nghĩ thật kỹ, tôi xin phép trả lời anh sau."
            },
            {
                "ja": "海外で生活する上で、現地のマナーを知ることは大切だ。",
                "vi": "Trong việc sinh sống ở nước ngoài, hiểu biết phép lịch sự địa phương rất quan trọng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜間 / 〜間に",
        "reading_kana": "〜あいだ / 〜あいだに",
        "meaning_vi": "Trong suốt khoảng thời gian ~ (Aida); tranh thủ lúc ~ (Aidani)",
        "formation_rule": "Vている / Nの + 間（に）",
        "explanation_vi": "Phân biệt chuẩn: 「間」 dùng khi hành động B kéo dài suốt thời gian A; 「間に」 dùng khi hành động B xảy ra chớp nhoáng tại một điểm trong khoảng thời gian A.",
        "examples": [
            {
                "ja": "夏休みの間、毎日アルバイトをしていました。",
                "vi": "Trong suốt kỳ nghỉ hè, ngày nào tôi cũng đi làm thêm."
            },
            {
                "ja": "母が買い物に行っている間に、部屋を掃除しておいた。",
                "vi": "Trong lúc mẹ đang đi chợ, tôi đã dọn dẹp sẵn phòng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ままに",
        "reading_kana": "〜ままに",
        "meaning_vi": "Theo đúng như ~ (tâm trạng, lời nói, hoàn cảnh tự nhiên)",
        "formation_rule": "Vる・Vた / Nの + ままに",
        "explanation_vi": "Buông thả hoặc thuận theo dòng chảy tự nhiên mà không chống lại ('theo cảm xúc', 'theo hướng gió').",
        "examples": [
            {
                "ja": "風の吹くままに、船はゆっくりと進んでいった。",
                "vi": "Con thuyền cứ thế từ từ tiến đi theo chiều gió thổi."
            },
            {
                "ja": "思いのままに絵を描いてみる。",
                "vi": "Thử vẽ tranh theo đúng cảm xúc trong lòng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てみせる",
        "reading_kana": "〜てみせる",
        "meaning_vi": "Làm cho xem; quyết tâm chứng minh mình làm được ~",
        "formation_rule": "Vて + みせる",
        "explanation_vi": "Hai nghĩa: (1) làm mẫu cho người khác xem; (2) thể hiện quyết tâm sắt đá trước người khác ('nhất định tôi sẽ đỗ cho xem').",
        "examples": [
            {
                "ja": "次の試合では必ず勝ってみせます。",
                "vi": "Ở trận đấu tới tôi nhất định sẽ thắng cho mọi người xem."
            },
            {
                "ja": "難しそうなので、先生が一度やってみせてくれた。",
                "vi": "Vì trông có vẻ khó nên thầy giáo đã làm mẫu một lần cho chúng tôi xem."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜おそれがある",
        "reading_kana": "〜おそれがある",
        "meaning_vi": "Có nguy cơ / e rằng có khả năng xảy ra (điều xấu)",
        "formation_rule": "Vる / Nの + おそれがある",
        "explanation_vi": "Dùng trong dự báo thời tiết, bản tin, thông báo cảnh báo rủi ro hoặc thiệt hại có thể xảy ra.",
        "examples": [
            {
                "ja": "このままだと、川の水があふれるおそれがある。",
                "vi": "Cứ đà này thì có nguy cơ nước sông sẽ tràn bờ."
            },
            {
                "ja": "個人情報が漏れるおそれがあるので、パスワードを変更してください。",
                "vi": "Có nguy cơ rò rỉ thông tin cá nhân nên hãy đổi mật khẩu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜傾向がある",
        "reading_kana": "〜けいこうがある",
        "meaning_vi": "Có xu hướng ~",
        "formation_rule": "Vる・Vない / Nの + 傾向がある",
        "explanation_vi": "Miêu tả một khuynh hướng chung được quan sát thấy trong xã hội, số liệu thống kê hoặc tính cách.",
        "examples": [
            {
                "ja": "最近の若者はテレビをあまり見ない傾向がある。",
                "vi": "Giới trẻ gần đây có xu hướng ít xem tivi."
            },
            {
                "ja": "冬になると、風邪をひきやすくなる傾向がある。",
                "vi": "Cứ đến mùa đông là có xu hướng dễ bị cảm hơn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜一方だ",
        "reading_kana": "〜いっぽうだ",
        "meaning_vi": "Ngày càng ~ theo một chiều hướng (tăng hoặc giảm)",
        "formation_rule": "Vる (động từ biến đổi) + 一方だ",
        "explanation_vi": "Chỉ xu hướng biến đổi một chiều không dừng lại (tăng lên mãi, giảm xuống mãi, xấu đi mãi).",
        "examples": [
            {
                "ja": "物価は上がる一方で、生活が厳しくなっている。",
                "vi": "Vật giá ngày càng tăng không ngừng khiến cuộc sống trở nên khó khăn."
            },
            {
                "ja": "祖父の体調は良くなる一方なので安心した。",
                "vi": "Sức khỏe của ông nội ngày càng tốt lên nên tôi thấy yên tâm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜一方で",
        "reading_kana": "〜いっぽうで",
        "meaning_vi": "Một mặt thì ~, mặt khác thì ~",
        "formation_rule": "Thể thông thường (Aなな・Nである) + 一方で",
        "explanation_vi": "Nêu hai mặt song song hoặc trái ngược cùng tồn tại của một đối tượng hay tình huống.",
        "examples": [
            {
                "ja": "インターネットは便利な一方で、危険な面もある。",
                "vi": "Internet một mặt thì tiện lợi, nhưng mặt khác cũng có những nguy hiểm."
            },
            {
                "ja": "彼は昼は会社で働く一方で、夜は大学に通っている。",
                "vi": "Anh ấy ban ngày làm việc ở công ty, mặt khác buổi tối lại đi học đại học."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にすぎない",
        "reading_kana": "〜にすぎない",
        "meaning_vi": "Chỉ là ~ thôi, không hơn gì ~",
        "formation_rule": "Thể thông thường (Aな・N) + にすぎない",
        "explanation_vi": "Đánh giá mức độ của sự việc là nhỏ bé, không quan trọng hoặc không có gì đáng kể.",
        "examples": [
            {
                "ja": "それは単なる噂にすぎないので、気にしなくていい。",
                "vi": "Đó chỉ là tin đồn thôi nên không cần bận tâm đâu."
            },
            {
                "ja": "私がお手伝いしたといっても、ほんの少しにすぎません。",
                "vi": "Tuy nói là tôi giúp đỡ nhưng thực ra chỉ là chút xíu thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にほかならない",
        "reading_kana": "〜にほかならない",
        "meaning_vi": "Chính là ~ chứ không gì khác",
        "formation_rule": "N + にほかならない | 〜からにほかならない",
        "explanation_vi": "Khẳng định mạnh mẽ nguyên nhân hoặc bản chất duy nhất của một sự việc (văn viết trang trọng).",
        "examples": [
            {
                "ja": "成功したのは、毎日の努力の結果にほかならない。",
                "vi": "Thành công có được chính là kết quả của sự nỗ lực mỗi ngày chứ không gì khác."
            },
            {
                "ja": "厳しく叱るのは、君に期待しているからにほかならない。",
                "vi": "Mắng nghiêm khắc như vậy chính là vì kỳ vọng vào cậu chứ không vì gì khác."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を始め（として）",
        "reading_kana": "〜をはじめ（として）",
        "meaning_vi": "Bắt đầu tiêu biểu là ~, kể đến đầu tiên là ~",
        "formation_rule": "N + をはじめ（として）",
        "explanation_vi": "Đưa ra một ví dụ tiêu biểu nhất đứng đầu danh sách các đối tượng tương tự.",
        "examples": [
            {
                "ja": "社長をはじめとして、社員全員がイベントに参加した。",
                "vi": "Đứng đầu là giám đốc, toàn thể nhân viên đều tham gia sự kiện."
            },
            {
                "ja": "東京をはじめ、日本の大都市には便利な地下鉄がある。",
                "vi": "Tiêu biểu là Tokyo, các thành phố lớn ở Nhật đều có tàu điện ngầm tiện lợi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を問わず",
        "reading_kana": "〜をとわず",
        "meaning_vi": "Bất kể ~, không phân biệt ~",
        "formation_rule": "N + を問わず",
        "explanation_vi": "Không đặt giới hạn hay điều kiện phân biệt về tuổi tác, giới tính, kinh nghiệm, thời gian.",
        "examples": [
            {
                "ja": "この仕事は年齢や性別を問わず、誰でも応募できる。",
                "vi": "Công việc này bất kể tuổi tác hay giới tính, ai cũng có thể ứng tuyển."
            },
            {
                "ja": "このコンビニは昼夜を問わず、いつもお客さんが多い。",
                "vi": "Cửa hàng tiện lợi này bất kể ngày đêm lúc nào cũng đông khách."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜にかかわらず / 〜に（は）関係なく",
        "reading_kana": "〜にかかわらず",
        "meaning_vi": "Bất kể ~, không liên quan đến ~",
        "formation_rule": "N / Vる・Vない + にかかわらず",
        "explanation_vi": "Kết quả hoặc quy định được áp dụng bất chấp điều kiện, kết quả hay yếu tố đối lập.",
        "examples": [
            {
                "ja": "天候にかかわらず、イベントは予定通り開催します。",
                "vi": "Bất kể thời tiết thế nào, sự kiện vẫn sẽ được tổ chức đúng lịch."
            },
            {
                "ja": "経験の有無にかかわらず、やる気のある人を募集しています。",
                "vi": "Không phân biệt có kinh nghiệm hay chưa, chúng tôi đang tuyển người có nhiệt huyết."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に比べると / 〜に比べて",
        "reading_kana": "〜にくらべて",
        "meaning_vi": "So với ~ thì ~",
        "formation_rule": "N + に比べて / に比べると",
        "explanation_vi": "Đặt hai đối tượng lên bàn cân để làm nổi bật sự khác biệt của đối tượng chính.",
        "examples": [
            {
                "ja": "去年の夏に比べて、今年の夏はずいぶん涼しい。",
                "vi": "So với mùa hè năm ngoái thì mùa hè năm nay mát mẻ hơn hẳn."
            },
            {
                "ja": "東京に比べると、田舎のほうが物価が安い。",
                "vi": "Nếu so với Tokyo thì ở vùng quê vật giá rẻ hơn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜反面",
        "reading_kana": "〜はんめん",
        "meaning_vi": "Ngược lại, mặt khác thì ~ (hai mặt đối lập của cùng một sự vật)",
        "formation_rule": "Thể thông thường (Aなな・Nである) + 反面",
        "explanation_vi": "Thể hiện cùng một sự vật có cả ưu điểm và nhược điểm tồn tại song song trái ngược nhau.",
        "examples": [
            {
                "ja": "車は移動に便利な反面、維持費がたくさんかかる。",
                "vi": "Ô tô tuy tiện lợi cho việc di chuyển nhưng mặt khác lại tốn nhiều chi phí bảo trì."
            },
            {
                "ja": "自由な仕事である反面、収入が不安定になりやすい。",
                "vi": "Tuy là công việc tự do nhưng mặt khác thu nhập lại dễ bấp bênh."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に反して",
        "reading_kana": "〜にはんして",
        "meaning_vi": "Trái với ~ (dự đoán, kỳ vọng, quy định)",
        "formation_rule": "N + に反して / N + に反する + N",
        "explanation_vi": "Sự việc xảy ra đi ngược lại hoàn toàn với kỳ vọng, dự đoán hoặc quy tắc đặt ra.",
        "examples": [
            {
                "ja": "天気予報に反して、朝からずっと雨が降っている。",
                "vi": "Trái với dự báo thời tiết, trời mưa suốt từ sáng."
            },
            {
                "ja": "親の期待に反して、彼は大学へ行かずに就職した。",
                "vi": "Trái với kỳ vọng của bố mẹ, anh ấy không vào đại học mà đi làm luôn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜せいにして",
        "reading_kana": "〜せいにして",
        "meaning_vi": "Đổ lỗi cho ~",
        "formation_rule": "Nの + せいにする",
        "explanation_vi": "Đổ trách nhiệm thất bại hay sai sót của bản thân sang hoàn cảnh hoặc người khác.",
        "examples": [
            {
                "ja": "自分のミスを他人のせいにしてはいけない。",
                "vi": "Không được đổ lỗi sai của bản thân cho người khác."
            },
            {
                "ja": "寝不足を仕事のせいにしている。",
                "vi": "Anh ta cứ đổ lỗi việc thiếu ngủ là do công việc."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜だけあって",
        "reading_kana": "〜だけあって",
        "meaning_vi": "Quả không hổ danh là ~, xứng đáng với ~",
        "formation_rule": "Thể thông thường (Aなな・N) + だけあって",
        "explanation_vi": "Khen ngợi kết quả hoàn toàn tương xứng với danh tiếng, công sức hoặc giá trị đã biết.",
        "examples": [
            {
                "ja": "高級レストランだけあって、サービスも料理も最高だ。",
                "vi": "Quả không hổ danh là nhà hàng cao cấp, cả dịch vụ lẫn món ăn đều tuyệt vời."
            },
            {
                "ja": "毎日練習しただけあって、ピアノがとても上手になったね。",
                "vi": "Xứng đáng với công sức tập mỗi ngày, bạn đánh đàn piano giỏi lên hẳn rồi đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜だけのことはある",
        "reading_kana": "〜だけのことはある",
        "meaning_vi": "Đúng là bõ công ~, thảo nào ~",
        "formation_rule": "Thể thông thường (Aなな・N) + だけのことはある",
        "explanation_vi": "Bày tỏ sự thán phục khi thấy kết quả tương xứng với điều kiện hay nỗ lực đã bỏ ra.",
        "examples": [
            {
                "ja": "10年も住んでいただけのことはあって、東京の道に詳しい。",
                "vi": "Đúng là người đã sống ở đây tận 10 năm, anh ấy rành đường Tokyo thật."
            },
            {
                "ja": "高いだけのことはあって、このコートはとても暖かい。",
                "vi": "Đúng là tiền nào của nấy, chiếc áo khoác này ấm thật sự."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ほどではない",
        "reading_kana": "〜ほどではない",
        "meaning_vi": "Không đến mức như ~ đâu",
        "formation_rule": "Vる / N + ほどではない",
        "explanation_vi": "Giảm nhẹ mức độ đánh giá so với một ví dụ cao hơn.",
        "examples": [
            {
                "ja": "昨日は少し熱が出たが、学校を休むほどではなかった。",
                "vi": "Hôm qua tôi hơi sốt một chút nhưng không đến mức phải nghỉ học."
            },
            {
                "ja": "この料理は少し辛いが、食べられないほどではない。",
                "vi": "Món này hơi cay nhưng không đến nỗi không ăn được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜も〜ば〜も",
        "reading_kana": "〜も〜ば〜も",
        "meaning_vi": "Vừa ~ lại vừa ~ (liệt kê nhiều tính chất song song)",
        "formation_rule": "N1 + も + Vば / Aければ + N2 + も + V / A",
        "explanation_vi": "Kết hợp cấu trúc điều kiện 「ば」 với trợ từ 「も」 để liệt kê hai mặt cùng tồn tại (cả tốt lẫn xấu hoặc cùng khen).",
        "examples": [
            {
                "ja": "人生には楽しいこともあれば、つらいこともある。",
                "vi": "Trong cuộc đời có lúc vui thì cũng có lúc buồn."
            },
            {
                "ja": "この店は味もよければ、店員の態度も素晴らしい。",
                "vi": "Quán này đồ ăn vừa ngon mà thái độ nhân viên cũng tuyệt vời."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たり〜たりする",
        "reading_kana": "〜たり〜たりする",
        "meaning_vi": "Lúc thì ~ lúc thì ~; làm những việc như ~",
        "formation_rule": "Vた・Aかった・Nだった + り + Vた + りする",
        "explanation_vi": "Ngoài việc liệt kê hành động, ở N3 hay dùng với cặp từ trái nghĩa để chỉ sự thay đổi thất thường ('lúc nóng lúc lạnh', 'lúc đến lúc không').",
        "examples": [
            {
                "ja": "最近の天気は暑くなったり寒くなったりして、体調を崩しやすい。",
                "vi": "Thời tiết dạo này lúc nóng lúc lạnh nên rất dễ bị ốm."
            },
            {
                "ja": "日曜日は買い物に行ったり映画を見たりしました。",
                "vi": "Chủ nhật tôi đã đi mua sắm rồi xem phim các kiểu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ば〜ほど",
        "reading_kana": "〜ば〜ほど",
        "meaning_vi": "Càng ~ thì càng ~",
        "formation_rule": "Vば・Aければ・Aななら + Vる・Aい・Aな + ほど",
        "explanation_vi": "Biểu thị sự biến đổi tỷ lệ thuận tăng dần giữa hai vế khi lặp lại cùng một động từ hoặc tính từ.",
        "examples": [
            {
                "ja": "この曲は聞けば聞くほど好きになる。",
                "vi": "Bài hát này càng nghe càng thấy thích."
            },
            {
                "ja": "説明は短ければ短いほどわかりやすい。",
                "vi": "Lời giải thích càng ngắn gọn thì càng dễ hiểu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことだろう / 〜ことか",
        "reading_kana": "〜ことだろう",
        "meaning_vi": "Chắc hẳn là ~ biết bao!",
        "formation_rule": "どんなに・どれほど + ... + ことだろう",
        "explanation_vi": "Cảm thán kết hợp suy đoán mức độ cảm xúc của người khác.",
        "examples": [
            {
                "ja": "一人で海外に住むのは、どんなに不安なことだろう。",
                "vi": "Sống ở nước ngoài một mình chắc hẳn là bất an biết bao nhiêu."
            },
            {
                "ja": "再会できたとき、両親はどれほど喜ぶことだろう。",
                "vi": "Khi gặp lại được nhau, bố mẹ chắc hẳn sẽ vui mừng biết nhường nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てくれない / 〜てくれないか",
        "reading_kana": "〜てくれないか",
        "meaning_vi": "Bạn có thể giúp tôi ~ được không?",
        "formation_rule": "Vて + くれない（か） / もらえない（か）",
        "explanation_vi": "Câu nhờ vả thân mật hoặc lịch sự nhẹ nhàng trong giao tiếp thường nhật.",
        "examples": [
            {
                "ja": "ちょっと重いから、この荷物を持ってもらえない？",
                "vi": "Nặng quá, cậu cầm giúp mình hành lý này một chút được không?"
            },
            {
                "ja": "明日までに資料をチェックしてくれないか。",
                "vi": "Cậu kiểm tra giúp mình tài liệu trước ngày mai được không?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てはいけない / 〜ちゃいけない",
        "reading_kana": "〜ちゃいけない",
        "meaning_vi": "Không được phép ~ (dạng rút gọn khẩu ngữ)",
        "formation_rule": "Vて (て->ちゃ / で->じゃ) + いけない・だめ",
        "explanation_vi": "Hay xuất hiện trong đề Nghe hiểu Choukai M4/M5 để nhắc nhở hoặc ngăn cản.",
        "examples": [
            {
                "ja": "ここにゴミを捨てちゃいけないよ。",
                "vi": "Không được vứt rác ở đây đâu nhé."
            },
            {
                "ja": "そんなに急いで食べちゃだめだよ。",
                "vi": "Không được ăn vội vàng như thế đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜なければならない / 〜なきゃ",
        "reading_kana": "〜なきゃ",
        "meaning_vi": "Phải làm ~ (dạng rút gọn khẩu ngữ)",
        "formation_rule": "Vない (bỏ い) + きゃ（いけない・ならない）",
        "explanation_vi": "Dạng rút gọn tự nhiên thường xuyên xuất hiện trong hội thoại hàng ngày và đề thi Choukai.",
        "examples": [
            {
                "ja": "もうこんな時間だ。そろそろ帰らなきゃ。",
                "vi": "Đã giờ này rồi cơ à. Phải về thôi."
            },
            {
                "ja": "明日のプレゼンの準備をしなきゃいけない。",
                "vi": "Tôi phải chuẩn bị cho bài thuyết trình ngày mai."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てあげる / 〜てさしあげる / 〜てやる",
        "reading_kana": "〜てさしあげる",
        "meaning_vi": "Làm giúp cho ~ (kính ngữ / bình thường / cho bề dưới)",
        "formation_rule": "Vて + さしあげる / あげる / やる",
        "explanation_vi": "Phân biệt rõ ngôi bậc trong N3: 「てさしあげる」 dùng cho cấp trên/khách hàng (cẩn thận không dùng trực tiếp kiểu ép buộc); 「てやる」 dùng cho em nhỏ, động vật, cây cối.",
        "examples": [
            {
                "ja": "毎朝、庭の花に水をやっている。",
                "vi": "Sáng nào tôi cũng tưới nước cho hoa ngoài vườn."
            },
            {
                "ja": "先生のお荷物をお持ちしましょうか。",
                "vi": "Em cầm giúp thầy hành lý nhé ạ?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ていただく / 〜てもらう",
        "reading_kana": "〜ていただく",
        "meaning_vi": "Nhận được sự giúp đỡ ~ từ người trên",
        "formation_rule": "Vて + いただく / もらう",
        "explanation_vi": "Khiêm nhường ngữ của 「てもらう」, thể hiện lòng biết ơn khi được người trên hoặc khách hàng làm giúp việc gì.",
        "examples": [
            {
                "ja": "先生に論文の書き方を教えていただきました。",
                "vi": "Em đã được thầy giáo chỉ dạy cho cách viết luận văn."
            },
            {
                "ja": "先輩に仕事を手伝ってもらって、とても助かった。",
                "vi": "Nhờ được đàn anh giúp đỡ công việc nên tôi đỡ vất vả hơn nhiều."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てくださる / 〜てくれる",
        "reading_kana": "〜てくださる",
        "meaning_vi": "Người trên làm giúp cho mình (tôn kính ngữ)",
        "formation_rule": "Vて + くださる / くれる",
        "explanation_vi": "Tôn kính ngữ của 「てくれる」, chủ ngữ là người trên, thầy cô, cấp trên đã ban ơn giúp đỡ cho phía mình.",
        "examples": [
            {
                "ja": "部長がわざわざ駅まで迎えに来てくださいました。",
                "vi": "Trưởng phòng đã cất công ra tận ga đón tôi."
            },
            {
                "ja": "友達が誕生日に素敵なプレゼントをくれた。",
                "vi": "Bạn tôi đã tặng một món quà tuyệt vời vào ngày sinh nhật."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "お〜になる (Tôn kính ngữ)",
        "reading_kana": "お〜になる",
        "meaning_vi": "Làm ~ (tôn kính hành động của người trên)",
        "formation_rule": "お + Vます (bỏ ます) + になる",
        "explanation_vi": "Mẫu tôn kính ngữ cơ bản nhất cần nắm chắc ở N3 cho hành động của khách hàng, thầy cô, sếp.",
        "examples": [
            {
                "ja": "社長はもうお帰りになりましたか。",
                "vi": "Giám đốc đã về rồi phải không ạ?"
            },
            {
                "ja": "どうぞこちらでお待ちになってください。",
                "vi": "Xin mời quý khách ngồi đợi ở đây ạ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "お〜する / ご〜する (Khiêm nhường ngữ)",
        "reading_kana": "お〜する",
        "meaning_vi": "Xin phép làm ~ (hạ mình tôn trọng đối phương)",
        "formation_rule": "お + Vます (bỏ ます) + する | ご + Danh động từ (漢語) + する",
        "explanation_vi": "Dùng cho hành động của chính bản thân mình hướng tới người trên hoặc khách hàng.",
        "examples": [
            {
                "ja": "重いお荷物をお持ちしましょう。",
                "vi": "Để tôi mang giúp quý khách hành lý nặng ạ."
            },
            {
                "ja": "後ほど、担当者からご連絡いたします。",
                "vi": "Một lát nữa, người phụ trách sẽ liên lạc lại với quý khách ạ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ていただく / 〜させていただく",
        "reading_kana": "〜させていただく",
        "meaning_vi": "Xin phép được làm ~ (rất lịch sự khi xin phép)",
        "formation_rule": "Động từ sai khiến Vさせ + ていただく",
        "explanation_vi": "Cấu trúc khiêm nhường cực phổ biến trong công việc và thông báo tại Nhật khi muốn xin phép thực hiện việc gì đó.",
        "examples": [
            {
                "ja": "本日は少し早めに帰らせていただきます。",
                "vi": "Hôm nay tôi xin phép được về sớm một chút ạ."
            },
            {
                "ja": "自己紹介をさせていただきます。",
                "vi": "Tôi xin phép được tự giới thiệu về bản thân."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜られる (Bị động - 受け身)",
        "reading_kana": "〜られる",
        "meaning_vi": "Bị ~, được ~ (câu bị động trực tiếp / gián tiếp)",
        "formation_rule": "V1(あ段)+れる | V2+られる | する->される | くる->こられる",
        "explanation_vi": "Ngoài bị động thông thường, tiếng Nhật có bị động phiền toái (被害の受け身) như bị mưa làm ướt, bị em khóc làm mất ngủ.",
        "examples": [
            {
                "ja": "帰り道で急な雨に降られて、びしょ濡れになった。",
                "vi": "Trên đường về bị dính cơn mưa bất chợt nên ướt sũng cả người."
            },
            {
                "ja": "先生に作文をほめられて嬉しかった。",
                "vi": "Được thầy giáo khen bài văn nên tôi rất vui."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜させる (Sai khiến - 使役)",
        "reading_kana": "〜させる",
        "meaning_vi": "Bắt ~ làm; cho phép ~ làm",
        "formation_rule": "V1(あ段)+せる | V2+させる | する->させる | くる->こさせる",
        "explanation_vi": "Diễn tả việc bắt buộc hoặc cho phép đối tượng khác thực hiện hành động.",
        "examples": [
            {
                "ja": "母は毎日子どもに野菜を食べさせている。",
                "vi": "Người mẹ ngày nào cũng bắt con ăn rau."
            },
            {
                "ja": "行きたがっているから、行かせてあげよう。",
                "vi": "Vì nó đang muốn đi lắm nên hãy cho nó đi đi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜させられる (Sai khiến bị động)",
        "reading_kana": "〜させられる",
        "meaning_vi": "Bị bắt phải làm ~ (miễn cưỡng)",
        "formation_rule": "V1(あ段)+される (trừ す->させられる) | V2+させられる | する->させられる",
        "explanation_vi": "Thể hiện cảm giác bị ép buộc làm việc mình không muốn bởi người khác hoặc hoàn cảnh.",
        "examples": [
            {
                "ja": "忘年会でみんなの前で歌を歌わされた。",
                "vi": "Ở tiệc tất niên tôi bị ép lên hát trước mặt mọi người."
            },
            {
                "ja": "部長に毎日残業させられて大変だ。",
                "vi": "Ngày nào cũng bị trưởng phòng bắt tăng ca, vất vả quá."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ように見える / 〜ように聞こえる",
        "reading_kana": "〜ようにみえる",
        "meaning_vi": "Trông có vẻ như ~ / Nghe có vẻ như ~",
        "formation_rule": "Thể thông thường (Aなな・Nの) + ように見える・聞こえる",
        "explanation_vi": "Mô tả ấn tượng bên ngoài qua thị giác hoặc thính giác dù thực tế có thể không hoàn toàn như thế.",
        "examples": [
            {
                "ja": "彼はいつも落ち着いていて、自信があるように見える。",
                "vi": "Anh ấy lúc nào cũng điềm tĩnh nên trông có vẻ rất tự tin."
            },
            {
                "ja": "今の言葉は少し冷たい言い方のように聞こえた。",
                "vi": "Lời nói vừa rồi nghe có vẻ hơi lạnh lùng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようになっている",
        "reading_kana": "〜ようになっている",
        "meaning_vi": "Được thiết kế / cấu tạo để ~",
        "formation_rule": "Vる / Vない + ようになっている",
        "explanation_vi": "Giải thích cơ chế hoạt động tự động của máy móc hoặc quy trình hệ thống.",
        "examples": [
            {
                "ja": "このドアは人が近づくと自動で開くようになっている。",
                "vi": "Cánh cửa này được thiết kế tự động mở ra khi có người đến gần."
            },
            {
                "ja": "ミスがあれば、すぐにエラーが出るようになっている。",
                "vi": "Hệ thống được thiết lập để nếu có lỗi sẽ báo ngay lập tức."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜はずだった",
        "reading_kana": "〜はずだった",
        "meaning_vi": "Đáng lẽ ra đã ~ (nhưng thực tế lại khác)",
        "formation_rule": "Vる / Nの + はずだった（のに）",
        "explanation_vi": "Thể hiện sự thất vọng hoặc bất ngờ vì kế hoạch/dự kiến ban đầu không diễn ra như mong đợi.",
        "examples": [
            {
                "ja": "今日届くはずだった荷物が、まだ来ていない。",
                "vi": "Bưu kiện đáng lẽ hôm nay phải giao tới mà giờ vẫn chưa thấy đâu."
            },
            {
                "ja": "もっと簡単に終わるはずだったのに、時間がかかった。",
                "vi": "Đáng lẽ phải xong dễ dàng hơn thế mà lại mất quá nhiều thời gian."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てほしい / 〜ないでほしい",
        "reading_kana": "〜てほしい",
        "meaning_vi": "Muốn ai đó làm / đừng làm ~",
        "formation_rule": "Vて / Vないで + ほしい",
        "explanation_vi": "Bày tỏ mong muốn đối với hành động của người khác (dùng với người ngang hàng hoặc cấp dưới).",
        "examples": [
            {
                "ja": "誰にもこの秘密を話さないでほしい。",
                "vi": "Tôi muốn bạn đừng kể bí mật này cho ai cả."
            },
            {
                "ja": "困ったときは、遠慮なく相談してほしい。",
                "vi": "Lúc gặp khó khăn, tôi mong bạn đừng ngại mà hãy tâm sự với tôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というふうに",
        "reading_kana": "〜というふうに",
        "meaning_vi": "Theo cách như thế, theo chiều hướng ~",
        "formation_rule": "Thể thông thường + というふうに",
        "explanation_vi": "Tóm tắt phương thức hoặc quá trình diễn ra theo kiểu như đã trình bày.",
        "examples": [
            {
                "ja": "最初は漢字、次に文法というふうに順番に勉強しよう。",
                "vi": "Hãy học theo thứ tự như thế này: đầu tiên là chữ Hán, tiếp theo là ngữ pháp."
            },
            {
                "ja": "すべてがうまくいくというふうには考えにくい。",
                "vi": "Khó mà nghĩ rằng mọi việc sẽ suôn sẻ hết theo cách như vậy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜わけでもない",
        "reading_kana": "〜わけでもない",
        "meaning_vi": "Cũng không hẳn là ~ đâu",
        "formation_rule": "Thể thông thường (Aなな・Nな/の) + わけでもない",
        "explanation_vi": "Mềm mỏng hơn 「わけではない」, dùng khi bác bỏ nhẹ nhàng một khả năng hay nhận định.",
        "examples": [
            {
                "ja": "特に忙しいわけでもないのに、なんとなくやる気が出ない。",
                "vi": "Cũng không hẳn là bận rộn gì lắm thế mà tự nhiên chẳng có hứng làm việc."
            },
            {
                "ja": "お金がなくて買えないわけでもないが、今は必要ないと思う。",
                "vi": "Cũng không phải không có tiền mua nhưng tôi thấy hiện tại chưa cần thiết."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というものではない",
        "reading_kana": "〜というものではない",
        "meaning_vi": "Không phải chuyện đơn giản là ~",
        "formation_rule": "Thể thông thường + というものではない",
        "explanation_vi": "Bác bỏ quan điểm phiến diện, đơn giản hóa vấn đề.",
        "examples": [
            {
                "ja": "たくさん勉強すれば誰でもすぐ話せるようになるというものではない。",
                "vi": "Không phải cứ học nhiều là ai cũng nói được ngay đâu."
            },
            {
                "ja": "謝れば何でも許されるというものではない。",
                "vi": "Không phải cứ xin lỗi là chuyện gì cũng được tha thứ đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものがある",
        "reading_kana": "〜ものがある",
        "meaning_vi": "Có một nét gì đó rất ~ (khó diễn tả thành lời)",
        "formation_rule": "Vる / Aい / Aなな + ものがある",
        "explanation_vi": "Cảm nhận sâu sắc rằng sự việc mang một tính chất đặc biệt, nổi bật.",
        "examples": [
            {
                "ja": "彼の演奏には、人の心を動かすものがある。",
                "vi": "Trong màn trình diễn của anh ấy có một sức hút chạm tới trái tim người nghe."
            },
            {
                "ja": "この計画には少し無理があるものを感じる。",
                "vi": "Tôi cảm thấy kế hoạch này có điểm hơi gượng ép."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ないものか / 〜ないものだろうか",
        "reading_kana": "〜ないものか",
        "meaning_vi": "Liệu có cách nào để ~ không nhỉ? (ước mong tha thiết)",
        "formation_rule": "Vない (thể khả năng) + ものか / ものだろうか",
        "explanation_vi": "Thể hiện nguyện vọng cháy bỏng muốn đạt được điều gì đó dù biết rằng rất khó thực hiện.",
        "examples": [
            {
                "ja": "もっと早く仕事が終わらないものだろうか。",
                "vi": "Không biết có cách nào để công việc xong sớm hơn được không nhỉ?"
            },
            {
                "ja": "なんとか戦争をなくすことはできないものか。",
                "vi": "Liệu có cách nào xóa bỏ chiến tranh được không cơ chứ?"
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とかで",
        "reading_kana": "〜とかで",
        "meaning_vi": "Nghe nói vì lý do đại loại như ~ nên",
        "formation_rule": "Thể thông thường + とかで",
        "explanation_vi": "Nêu lý do mang tính nghe kể lại, chưa trực tiếp xác nhận kỹ càng.",
        "examples": [
            {
                "ja": "電車の事故があったとかで、山田さんは遅れているらしい。",
                "vi": "Nghe bảo hình như do có tai nạn tàu điện nên anh Yamada đang đến muộn."
            },
            {
                "ja": "風邪をひいたとかで、今日は欠席だそうです。",
                "vi": "Nghe nói vì bị cảm hay sao ấy nên hôm nay bạn ấy nghỉ học."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とか〜とか言う",
        "reading_kana": "〜とかいう",
        "meaning_vi": "Gì gì đó tên là ~ (không nhớ chính xác tên)",
        "formation_rule": "N / cụm từ + とかいう + N",
        "explanation_vi": "Dùng khi nhắc đến một cái tên người, địa danh hoặc món đồ mà mình mới nghe qua, chưa rõ lắm.",
        "examples": [
            {
                "ja": "佐藤とかいう人から電話がかかってきましたよ。",
                "vi": "Có điện thoại gọi đến từ một người tên là Sato gì đó đấy."
            },
            {
                "ja": "最近できた「サクラ」とかいうカフェに行ってみた。",
                "vi": "Tôi đã đi thử quán cà phê mới mở tên là Sakura gì đó."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜なんて",
        "reading_kana": "〜なんて",
        "meaning_vi": "Cái chuyện như ~ mà (ngạc nhiên, coi nhẹ hoặc cảm xúc mạnh)",
        "formation_rule": "N / Thể thông thường + なんて",
        "explanation_vi": "Dùng trong khẩu ngữ thay cho 「など」「とは」 để nhấn mạnh sự bất ngờ, không tin nổi hoặc xem nhẹ.",
        "examples": [
            {
                "ja": "あんなに仲が良かった二人が別れるなんて信じられない。",
                "vi": "Hai người thân thiết đến thế mà lại chia tay, thật không thể tin nổi."
            },
            {
                "ja": "テストの点数が悪いなんて、どうでもいいとは言えない。",
                "vi": "Chuyện điểm thi kém thì không thể nói là sao cũng được đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜なんか / 〜など",
        "reading_kana": "〜なんか",
        "meaning_vi": "Những thứ như ~ (khiêm tốn, coi nhẹ hoặc đưa ví dụ)",
        "formation_rule": "N + なんか / など",
        "explanation_vi": "「なんか」 là dạng khẩu ngữ của 「など」, hay dùng khi tự hạ thấp mình hoặc nêu ví dụ đại diện.",
        "examples": [
            {
                "ja": "私なんかにできるでしょうか。",
                "vi": "Một người như tôi liệu có làm nổi không ạ?"
            },
            {
                "ja": "休みの日は映画なんかを見てのんびりしています。",
                "vi": "Ngày nghỉ tôi thường xem phim phọt các thứ rồi thư giãn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てこそ",
        "reading_kana": "〜てこそ",
        "meaning_vi": "Chính khi làm ~ rồi thì mới (nhận ra giá trị thật sự)",
        "formation_rule": "Vて + こそ",
        "explanation_vi": "Nhấn mạnh điều kiện tiên quyết: chỉ sau khi trực tiếp trải qua hành động A mới thực sự thấu hiểu hay đạt được kết quả B.",
        "examples": [
            {
                "ja": "自分で働いてこそ、お金のありがたみがわかる。",
                "vi": "Chính khi tự mình đi làm kiếm tiền mới hiểu được giá trị của đồng tiền."
            },
            {
                "ja": "失敗を経験してこそ、大きく成長できるものだ。",
                "vi": "Chính khi trải qua thất bại thì con người ta mới trưởng thành vượt bậc được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜からといって",
        "reading_kana": "〜からといって",
        "meaning_vi": "Dù nói là vì ~ đi nữa (cũng không hẳn/không được phép ~)",
        "formation_rule": "Thể thông thường + からといって",
        "explanation_vi": "Phản bác lại sự suy diễn hay biện hộ dựa trên lý do ở vế 1 ('không phải cứ vì A mà B').",
        "examples": [
            {
                "ja": "忙しいからといって、朝ご飯を抜くのは体によくない。",
                "vi": "Dù nói là bận rộn đi nữa thì việc bỏ bữa sáng cũng không tốt cho sức khỏe."
            },
            {
                "ja": "日本に住んでいるからといって、全員が漢字を書けるわけではない。",
                "vi": "Không phải cứ sống ở Nhật là ai cũng viết được chữ Hán đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜からには",
        "reading_kana": "〜からには",
        "meaning_vi": "Một khi đã ~ thì phải ~ (quyết tâm, trách nhiệm)",
        "formation_rule": "Thể thông thường (Aなである・Nである) + からには",
        "explanation_vi": "Nêu quyết tâm, nghĩa vụ hoặc phán đoán đương nhiên sau khi một sự việc đã được xác định chắc chắn.",
        "examples": [
            {
                "ja": "引き受けたからには、最後まで責任を持ってやり遂げたい。",
                "vi": "Một khi đã nhận lời thì tôi muốn có trách nhiệm làm đến cùng."
            },
            {
                "ja": "日本へ留学するからには、日本語をマスターして帰りたい。",
                "vi": "Đã sang Nhật du học thì tôi muốn nắm vững tiếng Nhật rồi mới về."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜以上（は）",
        "reading_kana": "〜いじょう（は）",
        "meaning_vi": "Một khi đã ~ thì (đương nhiên phải ~)",
        "formation_rule": "Thể thông thường (Aなである・Nである) + 以上（は）",
        "explanation_vi": "Trang trọng hơn 「からには」, nhấn mạnh điều kiện đã thành sự thật không thể rút lại nên tất yếu phải làm vế sau.",
        "examples": [
            {
                "ja": "約束した以上は、どんなことがあっても守らなければならない。",
                "vi": "Một khi đã hứa thì dù có chuyện gì xảy ra cũng phải giữ lời."
            },
            {
                "ja": "プロとして働く以上、常に高い意識を持つべきだ。",
                "vi": "Một khi đã làm việc với tư cách chuyên nghiệp thì lúc nào cũng nên giữ ý thức cao."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜っこない",
        "reading_kana": "〜っこない",
        "meaning_vi": "Làm gì có chuyện ~ được! (khẳng định không thể)",
        "formation_rule": "Vます (bỏ ます) + っこない",
        "explanation_vi": "Cách nói thân mật phủ định hoàn toàn khả năng thành công của hành động.",
        "examples": [
            {
                "ja": "こんな分厚い辞書、一週間で覚えられっこないよ。",
                "vi": "Cuốn từ điển dày cộp thế này làm sao mà nhớ hết trong một tuần được chứ."
            },
            {
                "ja": "練習しないで勝てっこない。",
                "vi": "Không luyện tập thì đời nào thắng nổi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜たところで",
        "reading_kana": "〜たところで",
        "meaning_vi": "Dù có làm ~ đi chăng nữa thì (cũng vô ích / chẳng ăn thua)",
        "formation_rule": "Vた + ところで",
        "explanation_vi": "Giả định có làm hành động ở vế 1 thì kết quả ở vế 2 vẫn tiêu cực hoặc không mang lại tác dụng gì.",
        "examples": [
            {
                "ja": "今さら急いで走ったところで、飛行機には間に合わない。",
                "vi": "Bây giờ có chạy thục mạng đi chăng nữa thì cũng chẳng kịp máy bay đâu."
            },
            {
                "ja": "そんな人に相談したところで、いい解決策は出ないだろう。",
                "vi": "Có hỏi ý kiến người như thế thì chắc cũng chẳng ra được giải pháp hay đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜としたら / 〜とすれば",
        "reading_kana": "〜としたら",
        "meaning_vi": "Giả sử mà ~ thì",
        "formation_rule": "Thể thông thường + としたら / とすれば",
        "explanation_vi": "Đặt ra một giả thiết chưa xảy ra hoặc không có thật để bàn luận xem kết quả sẽ thế nào.",
        "examples": [
            {
                "ja": "もし一億円当たったとしたら、何に使いますか。",
                "vi": "Giả sử bạn trúng xổ số 100 triệu yên thì bạn sẽ tiêu vào việc gì?"
            },
            {
                "ja": "彼の言っていることが本当だとすれば、大変な問題だ。",
                "vi": "Nếu điều anh ấy nói là sự thật thì đây là vấn đề lớn đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ないまでも",
        "reading_kana": "〜ないまでも",
        "meaning_vi": "Tuy không đến mức ~ nhưng ít nhất cũng ~",
        "formation_rule": "Vない + までも",
        "explanation_vi": "Không đòi hỏi đạt mức lý tưởng cao nhất ở vế 1, chỉ mong đạt được mức chấp nhận tối thiểu ở vế 2.",
        "examples": [
            {
                "ja": "満点とは言わないまでも、合格点は取りたい。",
                "vi": "Tuy không dám nói đạt điểm tối đa nhưng ít nhất cũng muốn đạt điểm đỗ."
            },
            {
                "ja": "毎日会えないまでも、せめて電話くらいはしたい。",
                "vi": "Dù không gặp được mỗi ngày nhưng ít ra cũng muốn gọi điện nói chuyện."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とはいえ",
        "reading_kana": "〜とはいえ",
        "meaning_vi": "Tuy nói là ~ nhưng mà ~ (văn viết)",
        "formation_rule": "Thể thông thường (Aな・N) + とはいえ",
        "explanation_vi": "Dạng trang trọng hơn của 「といっても」 hoặc 「けれども」, thừa nhận vế 1 đúng nhưng thực tế vế 2 vẫn khác.",
        "examples": [
            {
                "ja": "3月に入ったとはいえ、まだまだ寒い日が続いている。",
                "vi": "Tuy đã bước sang tháng 3 nhưng những ngày rét vẫn còn tiếp diễn."
            },
            {
                "ja": "小さな店とはいえ、味は一流レストランに負けない。",
                "vi": "Tuy là một cửa hàng nhỏ nhưng hương vị không thua kém nhà hàng hàng đầu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜からすると / 〜からすれば",
        "reading_kana": "〜からすると",
        "meaning_vi": "Nhìn từ góc độ ~ mà xét; dựa vào dấu hiệu ~ mà đoán",
        "formation_rule": "N + からすると / からすれば",
        "explanation_vi": "Dựa vào lập trường của đối tượng hoặc căn cứ quan sát để đưa ra suy đoán/đánh giá.",
        "examples": [
            {
                "ja": "この店の雰囲気からすると、かなり高級そうだ。",
                "vi": "Nhìn từ bầu không khí của quán này thì có vẻ khá cao cấp đấy."
            },
            {
                "ja": "親の立場からすれば、子どもの安全が一番心配だ。",
                "vi": "Xét từ lập trường của bậc làm cha mẹ thì sự an toàn của con cái là đáng lo nhất."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜から見ると / 〜から見れば",
        "reading_kana": "〜からみると",
        "meaning_vi": "Nhìn từ góc nhìn của ~ thì",
        "formation_rule": "N + から見ると / から見れば / から見て",
        "explanation_vi": "Đánh giá một sự việc theo quan điểm của một chủ thể cụ thể hoặc dựa trên tiêu chí nào đó.",
        "examples": [
            {
                "ja": "外国人の目から見ると、日本の満員電車は驚くべき光景だそうだ。",
                "vi": "Nhìn từ con mắt người nước ngoài thì nghe nói tàu điện đông nghẹt ở Nhật là cảnh tượng đáng kinh ngạc."
            },
            {
                "ja": "過去のデータから見て、来月の売上は増えるはずだ。",
                "vi": "Nhìn từ dữ liệu quá khứ thì doanh thu tháng sau hẳn là sẽ tăng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜からいうと / 〜からいえば",
        "reading_kana": "〜からいうと",
        "meaning_vi": "Nói về mặt ~ thì",
        "formation_rule": "N + からいうと / からいえば",
        "explanation_vi": "Đưa ra nhận định dựa trên tiêu chuẩn hay khía cạnh đang được xét đến.",
        "examples": [
            {
                "ja": "実力からいえば、彼が優勝する可能性が一番高い。",
                "vi": "Nói về thực lực thì khả năng anh ấy vô địch là cao nhất."
            },
            {
                "ja": "予算の面からいうと、このプランは少し厳しい。",
                "vi": "Nói từ khía cạnh ngân sách thì phương án này hơi căng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てみなければわからない",
        "reading_kana": "〜てみなければわからない",
        "meaning_vi": "Không thử ~ thì không thể biết trước được",
        "formation_rule": "Vて + みなければわからない",
        "explanation_vi": "Khuyên nên mạnh dạn hành động trước khi vội phán xét kết quả.",
        "examples": [
            {
                "ja": "何事もやってみなければわからないものだ。",
                "vi": "Chuyện gì cũng vậy, không thử làm thì không thể biết được đâu."
            },
            {
                "ja": "食べてみなければ美味しいかどうかわからないよ。",
                "vi": "Không ăn thử thì làm sao biết ngon hay không chứ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜きりがない",
        "reading_kana": "〜きりがない",
        "meaning_vi": "Không có điểm dừng, chẳng biết bao giờ mới hết",
        "formation_rule": "Vる / Vた + り + きりがない",
        "explanation_vi": "Càng làm hoặc càng kể thì càng kéo dài vô tận, không thể dứt điểm.",
        "examples": [
            {
                "ja": "細かいことを気にしだしたら、きりがないよ。",
                "vi": "Cứ bắt đầu để ý mấy chuyện vụn vặt thì chẳng bao giờ hết được đâu."
            },
            {
                "ja": "人間の欲望にはきりがないものだ。",
                "vi": "Lòng tham của con người vốn dĩ không có giới hạn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜どころではない",
        "reading_kana": "〜どころではない",
        "meaning_vi": "Không phải lúc / chẳng còn tâm trí đâu mà ~",
        "formation_rule": "N / Vる + どころではない",
        "explanation_vi": "Tình huống hiện tại quá khẩn cấp hoặc bận rộn, khó khăn đến mức không thể nghĩ tới chuyện khác.",
        "examples": [
            {
                "ja": "来週が締め切りなので、今は旅行どころではない。",
                "vi": "Tuần sau là hạn chót rồi nên giờ không phải lúc đi du lịch đâu."
            },
            {
                "ja": "熱が39度もあって、仕事どころではなかった。",
                "vi": "Sốt tận 39 độ nên chẳng còn sức đâu mà làm việc nữa."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ずにすむ / 〜ないですむ",
        "reading_kana": "〜ずにすむ",
        "meaning_vi": "Tránh được việc phải ~, không cần phải ~ mà vẫn ổn",
        "formation_rule": "Vない (bỏ ない) + ずにすむ (する -> せずにすむ)",
        "explanation_vi": "May mắn hoặc nhờ cách xử lý tốt nên tránh được một việc phiền toái hay bất lợi.",
        "examples": [
            {
                "ja": "傘を借りたので、雨に濡れずにすんだ。",
                "vi": "Vì mượn được ô nên tôi đã không bị ướt mưa."
            },
            {
                "ja": "早く予約しておいたので、長い列に並ばずにすんだ。",
                "vi": "Nhờ đặt chỗ trước sớm nên tôi không phải xếp hàng dài."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ずにいる",
        "reading_kana": "〜ずにいる",
        "meaning_vi": "Vẫn giữ trạng thái không làm ~",
        "formation_rule": "Vない (bỏ ない) + ずにいる",
        "explanation_vi": "Chủ ý hoặc vì chần chừ mà vẫn chưa thực hiện việc đáng lẽ phải làm.",
        "examples": [
            {
                "ja": "借りた本を返さずにいるうちに、半年も経ってしまった。",
                "vi": "Cứ để thế mãi chưa trả cuốn sách đã mượn, thoắt cái đã trôi qua nửa năm."
            },
            {
                "ja": "本当のことを言えずにいて、ずっと悩んでいる。",
                "vi": "Vẫn chưa nói ra được sự thật nên tôi cứ trăn trở mãi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜のもとで / 〜のもとに",
        "reading_kana": "〜のもとで",
        "meaning_vi": "Dưới sự hướng dẫn / bảo hộ / điều kiện của ~",
        "formation_rule": "N + のもとで / のもとに",
        "explanation_vi": "Chỉ môi trường, sự chỉ đạo của thầy cô/người hướng dẫn hoặc hoàn cảnh quy định nào đó.",
        "examples": [
            {
                "ja": "有名な先生のもとで、3年間ピアノを学んだ。",
                "vi": "Tôi đã học piano suốt 3 năm dưới sự chỉ dạy của một thầy giáo nổi tiếng."
            },
            {
                "ja": "厳しい条件のもとに、交渉が進められた。",
                "vi": "Cuộc đàm phán đã được tiến hành dưới những điều kiện khắt khe."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に代わって / 〜に代わり",
        "reading_kana": "〜にかわって",
        "meaning_vi": "Thay mặt cho ~, thay thế cho ~",
        "formation_rule": "N + に代わって / に代わり",
        "explanation_vi": "Thay thế vai trò, vị trí hoặc đại diện cho một người/vật khác (trang trọng hơn 「〜の代わりに」).",
        "examples": [
            {
                "ja": "風邪をひいた社長に代わって、副社長があいさつをした。",
                "vi": "Thay mặt giám đốc bị cảm, phó giám đốc đã lên phát biểu chào hỏi."
            },
            {
                "ja": "手紙に代わって、今ではメールが広く使われている。",
                "vi": "Thay cho thư tay, ngày nay email được sử dụng rộng rãi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に加えて",
        "reading_kana": "〜にくわえて",
        "meaning_vi": "Thêm vào đó, cộng thêm ~",
        "formation_rule": "N + に加えて",
        "explanation_vi": "Bổ sung thêm một yếu tố mới vào yếu tố đã có từ trước (thường dùng trong văn viết).",
        "examples": [
            {
                "ja": "大雨に加えて、強い風まで吹き始めた。",
                "vi": "Cộng thêm mưa lớn, cả gió mạnh cũng bắt đầu thổi."
            },
            {
                "ja": "英語力に加えて、パソコンのスキルも求められている。",
                "vi": "Ngoài năng lực tiếng Anh, kỹ năng máy tính cũng được yêu cầu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に沿って",
        "reading_kana": "〜にそって",
        "meaning_vi": "Dọc theo ~; tuân theo ~ (kế hoạch, chính sách)",
        "formation_rule": "N + に沿って / に沿った + N",
        "explanation_vi": "Đi dọc theo con đường/bờ sông, hoặc hành động bám sát theo chủ trương, kế hoạch đã đề ra.",
        "examples": [
            {
                "ja": "川に沿って美しい桜並木が続いている。",
                "vi": "Dọc theo bờ sông là hàng cây hoa anh đào tuyệt đẹp trải dài."
            },
            {
                "ja": "会社の基本方針に沿って、新しい計画を立てた。",
                "vi": "Chúng tôi đã lập kế hoạch mới bám sát theo phương châm cơ bản của công ty."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜に応じて",
        "reading_kana": "〜におうじて",
        "meaning_vi": "Tùy theo ~, tương ứng với ~ (điều chỉnh cho phù hợp)",
        "formation_rule": "N + に応じて / に応じた + N",
        "explanation_vi": "Thay đổi cách xử lý, mức độ hoặc dịch vụ để đáp ứng phù hợp với từng tình huống hay năng lực.",
        "examples": [
            {
                "ja": "学生のレベルに応じて、クラスを分けている。",
                "vi": "Chia lớp học tương ứng theo trình độ của từng học sinh."
            },
            {
                "ja": "季節に応じた食材を使った料理が楽しめる。",
                "vi": "Có thể thưởng thức những món ăn sử dụng nguyên liệu phù hợp theo mùa."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜につけて",
        "reading_kana": "〜につけて",
        "meaning_vi": "Cứ mỗi khi ~ (lại tự nhiên cảm thấy/nhớ đến)",
        "formation_rule": "Vる / N + につけて",
        "explanation_vi": "Thường đi với các động từ cảm xúc/ký ức (思い出す, 考える) khi tiếp xúc với một hình ảnh hay sự việc gợi nhớ.",
        "examples": [
            {
                "ja": "この写真を見るにつけて、楽しかった学生時代を思い出す。",
                "vi": "Mỗi lần nhìn bức ảnh này, tôi lại nhớ về thời sinh viên vui vẻ."
            },
            {
                "ja": "何かにつけて、母は私のことを心配してくれる。",
                "vi": "Hễ có chuyện gì là mẹ lại lo lắng cho tôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜をきっかけに（して）",
        "reading_kana": "〜をきっかけに（して）",
        "meaning_vi": "Lấy ~ làm bước ngoặt/cơ hội khởi đầu",
        "formation_rule": "N + をきっかけに（して）",
        "explanation_vi": "Chỉ một sự kiện đặc biệt tạo động lực hoặc bước ngoặt dẫn đến sự thay đổi lớn sau đó.",
        "examples": [
            {
                "ja": "日本のアニメを見たことをきっかけに、日本語を勉強し始めた。",
                "vi": "Nhân cơ hội xem phim hoạt hình Nhật, tôi đã bắt đầu học tiếng Nhật."
            },
            {
                "ja": "結婚をきっかけに、新しい家へ引っ越した。",
                "vi": "Lấy cột mốc kết hôn, chúng tôi đã chuyển đến ngôi nhà mới."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜を契機に",
        "reading_kana": "〜をけいきに",
        "meaning_vi": "Nhân dịp / lấy ~ làm bước ngoặt (trang trọng hơn をきっかけに)",
        "formation_rule": "N + を契機に（して）",
        "explanation_vi": "Dạng trang trọng dùng cho sự kiện lịch sử, cải cách công ty hoặc bước ngoặt xã hội lớn.",
        "examples": [
            {
                "ja": "オリンピックの開催を契機に、街の整備が進んだ。",
                "vi": "Nhân dịp tổ chức Olympic, việc chỉnh trang đô thị đã tiến triển mạnh."
            },
            {
                "ja": "創立50周年を契機に、社名を変更することになった。",
                "vi": "Nhân cột mốc kỷ niệm 50 năm thành lập, công ty quyết định đổi tên."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜というものだ",
        "reading_kana": "〜というものだ",
        "meaning_vi": "Đúng là như thế đấy (đúc kết nhận xét chung)",
        "formation_rule": "Thể thông thường + というものだ",
        "explanation_vi": "Khẳng định một chân lý hay nhận định hợp lẽ tự nhiên từ tình huống vừa nêu.",
        "examples": [
            {
                "ja": "助け合うのが本当の友達というものだ。",
                "vi": "Giúp đỡ lẫn nhau mới đúng là bạn bè thực sự."
            },
            {
                "ja": "努力せずに成功したいなんて、虫がよすぎるというものだ。",
                "vi": "Không nỗ lực mà đòi thành công thì đúng là tham lam quá đáng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようと思う / 〜ようと思っている",
        "reading_kana": "〜ようとおもう",
        "meaning_vi": "Định sẽ ~ (ý định vừa nảy ra hoặc ấp ủ từ trước)",
        "formation_rule": "Vよう (ý chí) + と思う / と思っている",
        "explanation_vi": "「と思う」 là ý định nảy ra ngay lúc nói; 「と思っている」 là dự định đã suy nghĩ từ trước đó.",
        "examples": [
            {
                "ja": "来月からジムに通おうと思っています。",
                "vi": "Từ tháng sau tôi đang tính sẽ đi tập gym."
            },
            {
                "ja": "疲れたから、今日はもう寝ようと思う。",
                "vi": "Mệt rồi nên hôm nay tôi định đi ngủ sớm đây."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜切る（完全に）",
        "reading_kana": "〜きる",
        "meaning_vi": "Làm hoàn tất sạch sẽ 100%",
        "formation_rule": "Vます (bỏ ます) + 切る",
        "explanation_vi": "Các cụm hay gặp ở N3: 「使い切る」 (dùng hết sạch), 「売り切れる」 (bán hết sạch), 「疲れ切る」 (mệt rã rời).",
        "examples": [
            {
                "ja": "今月のお小遣いを全部使い切ってしまった。",
                "vi": "Tôi đã tiêu sạch hết tiền tiêu vặt tháng này rồi."
            },
            {
                "ja": "人気のパンは午前中に売り切れてしまうことが多い。",
                "vi": "Bánh mì nổi tiếng thường hay bán hết sạch ngay trong buổi sáng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜直す（やり直す）",
        "reading_kana": "〜なおす",
        "meaning_vi": "Làm lại ~ (cho đúng hơn, tốt hơn)",
        "formation_rule": "Vます (bỏ ます) + 直す",
        "explanation_vi": "Thể hiện hành động sửa chữa, làm lại từ đầu hoặc xem xét lại: 「書き直す」「考え直す」「見直す」.",
        "examples": [
            {
                "ja": "間違いが多かったので、レポートを最初から書き直した。",
                "vi": "Vì nhiều lỗi sai quá nên tôi đã viết lại báo cáo từ đầu."
            },
            {
                "ja": "もう一度よく考え直してから、結論を出そう。",
                "vi": "Hãy suy nghĩ lại thật kỹ một lần nữa rồi hãy đưa ra kết luận."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜合う（相互動作）",
        "reading_kana": "〜あう",
        "meaning_vi": "Cùng nhau ~, lẫn nhau ~",
        "formation_rule": "Vます (bỏ ます) + 合う",
        "explanation_vi": "Chỉ hành động có sự tương tác qua lại giữa hai hay nhiều người: 「話し合う」「助け合う」「見つめ合う」.",
        "examples": [
            {
                "ja": "家族みんなで将来のことについて話し合った。",
                "vi": "Cả gia đình đã cùng nhau bàn bạc về chuyện tương lai."
            },
            {
                "ja": "困ったときはお互いに助け合いましょう。",
                "vi": "Lúc khó khăn hãy cùng giúp đỡ lẫn nhau nhé."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜という噂だ",
        "reading_kana": "〜といううわさだ",
        "meaning_vi": "Có tin đồn rằng ~",
        "formation_rule": "Thể thông thường + という噂だ / という話だ",
        "explanation_vi": "Truyền đạt thông tin dạng tin đồn hoặc câu chuyện truyền miệng.",
        "examples": [
            {
                "ja": "あの老舗のパン屋が来月閉店するという噂を聞いた。",
                "vi": "Tôi nghe tin đồn tiệm bánh mì lâu đời kia tháng sau sẽ đóng cửa."
            },
            {
                "ja": "次の部長は大阪から来るという話ですよ。",
                "vi": "Nghe nói trưởng phòng tiếp theo sẽ từ Osaka chuyển đến đấy."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜とされている",
        "reading_kana": "〜とされている",
        "meaning_vi": "Được cho là ~, được coi là ~ (nhận thức chung)",
        "formation_rule": "Thể thông thường + とされている",
        "explanation_vi": "Dùng trong báo chí, sách giáo khoa, văn phong khách quan để nêu quan điểm phổ biến hoặc quy định.",
        "examples": [
            {
                "ja": "規則正しい生活は健康に良いとされている。",
                "vi": "Cuộc sống điều độ được cho là tốt cho sức khỏe."
            },
            {
                "ja": "このお寺は800年前に建てられたとされている。",
                "vi": "Ngôi chùa này được cho là đã được xây dựng cách đây 800 năm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜と言われている",
        "reading_kana": "〜といわれている",
        "meaning_vi": "Người ta vẫn thường nói rằng ~",
        "formation_rule": "Thể thông thường + と言われている",
        "explanation_vi": "Giới thiệu quan niệm dân gian, truyền thuyết hoặc nhận định chung của xã hội.",
        "examples": [
            {
                "ja": "富士山は日本で一番美しい山だと言われている。",
                "vi": "Núi Phú Sĩ được người ta nói là ngọn núi đẹp nhất Nhật Bản."
            },
            {
                "ja": "朝の果物は体に良いと言われている。",
                "vi": "Người ta thường nói ăn hoa quả buổi sáng rất tốt cho cơ thể."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜と思われている / 〜と考えられている",
        "reading_kana": "〜とおもわれている",
        "meaning_vi": "Được nghĩ là / được cho rằng ~",
        "formation_rule": "Thể thông thường + と思われている / と考えられている",
        "explanation_vi": "Trình bày nhận định của số đông hoặc giới chuyên môn một cách khách quan.",
        "examples": [
            {
                "ja": "今後も人工知能の技術は急速に発展すると考えられている。",
                "vi": "Công nghệ trí tuệ nhân tạo được cho là sẽ tiếp tục phát triển nhanh chóng trong tương lai."
            },
            {
                "ja": "昔は地球が平らだと思われていた。",
                "vi": "Ngày xưa người ta từng nghĩ Trái Đất phẳng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜をめざして",
        "reading_kana": "〜をめざして",
        "meaning_vi": "Hướng tới mục tiêu ~",
        "formation_rule": "N + を目指して",
        "explanation_vi": "Diễn tả đích đến hoặc mục tiêu lớn mà bản thân phấn đấu đạt tới.",
        "examples": [
            {
                "ja": "プロのサッカー選手を目指して、毎日練習している。",
                "vi": "Hướng tới mục tiêu trở thành cầu thủ bóng đá chuyên nghiệp, ngày nào cậu ấy cũng tập luyện."
            },
            {
                "ja": "日本留学を目指して、日本語を猛勉強中だ。",
                "vi": "Tôi đang cật lực học tiếng Nhật hướng tới mục tiêu du học Nhật Bản."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ようがない",
        "reading_kana": "〜ようがない",
        "meaning_vi": "Không có cách nào để ~ được (bó tay)",
        "formation_rule": "Vます (bỏ ます) + ようがない",
        "explanation_vi": "Diễn tả sự bất lực hoàn toàn vì thiếu phương tiện hoặc điều kiện thực hiện.",
        "examples": [
            {
                "ja": "連絡先がわからないので、連絡のしようがない。",
                "vi": "Không biết thông tin liên lạc nên chẳng có cách nào để liên hệ được."
            },
            {
                "ja": "データが消えてしまったら、直しきれないというか直ししようがない。",
                "vi": "Dữ liệu mà mất sạch rồi thì đúng là hết cách cứu chữa."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ものなら",
        "reading_kana": "〜ものなら",
        "meaning_vi": "Nếu có thể làm ~ thì (ước muốn điều khó xảy ra)",
        "formation_rule": "Vられる (thể khả năng) + ものなら",
        "explanation_vi": "Thể hiện ước muốn làm một việc gần như bất khả thi ('nếu có thể quay ngược thời gian thì...').",
        "examples": [
            {
                "ja": "やり直せるものなら、あの日に戻ってやり直したい。",
                "vi": "Nếu có thể làm lại được thì tôi muốn quay về ngày hôm đó để làm lại."
            },
            {
                "ja": "一人で行けるものなら行ってごらん。",
                "vi": "Nếu tự đi một mình được thì cứ thử đi xem nào."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜上は",
        "reading_kana": "〜うえは",
        "meaning_vi": "Một khi đã ~ thì (buộc phải quyết tâm làm)",
        "formation_rule": "Vる・Vた + 上は",
        "explanation_vi": "Tương tự 「からには」「以上は」, nhấn mạnh một khi điều kiện đã được xác định thì tất yếu phải làm vế sau.",
        "examples": [
            {
                "ja": "試合に出る上は、優勝を目指して全力で戦う。",
                "vi": "Một khi đã ra sân thi đấu thì sẽ chiến đấu hết mình hướng tới chức vô địch."
            },
            {
                "ja": "引き受けた上は、最後まで責任を持ちます。",
                "vi": "Một khi đã nhận lời thì tôi sẽ chịu trách nhiệm đến cùng."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜しかない / 〜ほかない",
        "reading_kana": "〜しかない / 〜ほかない",
        "meaning_vi": "Chỉ còn cách ~ thôi (không còn lựa chọn nào khác)",
        "formation_rule": "Vる + しかない / ほかない",
        "explanation_vi": "Diễn tả tình huống không còn phương án nào khả dĩ hơn nên đành phải làm hành động đó.",
        "examples": [
            {
                "ja": "終電に乗り遅れたので、歩いて帰るしかない。",
                "vi": "Lỡ chuyến tàu cuối rồi nên chỉ còn cách đi bộ về thôi."
            },
            {
                "ja": "誰にも頼めないから、自分でやるほかない。",
                "vi": "Không nhờ được ai cả nên chỉ còn cách tự mình làm thôi."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜はもちろん",
        "reading_kana": "〜はもちろん",
        "meaning_vi": "~ thì đương nhiên rồi, mà ngay cả ~ cũng",
        "formation_rule": "N + はもちろん（のこと）",
        "explanation_vi": "Đưa ra điều hiển nhiên ở vế 1 để làm nổi bật thêm mức độ mở rộng ở vế 2.",
        "examples": [
            {
                "ja": "彼は英語はもちろん、中国語もペラペラだ。",
                "vi": "Anh ấy tiếng Anh thì đương nhiên rồi, đến cả tiếng Trung cũng nói lưu loát."
            },
            {
                "ja": "平日はもちろん、休日も混雑している店だ。",
                "vi": "Quán đó ngày thường đã đành, cuối tuần cũng đông nghịt khách."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜次第（しだい）",
        "reading_kana": "〜しだい",
        "meaning_vi": "Ngay sau khi ~ (thực hiện ngay); tùy thuộc vào ~",
        "formation_rule": "Vます (bỏ ます) + 次第 (ngay khi) | N + 次第だ (tùy vào)",
        "explanation_vi": "Hai nghĩa trọng tâm: (1) Vます + 次第 = ngay sau khi A hoàn tất sẽ làm ngay B; (2) N + 次第だ = kết quả tùy thuộc hoàn toàn vào N.",
        "examples": [
            {
                "ja": "準備ができ次第、すぐに出発しましょう。",
                "vi": "Ngay khi chuẩn bị xong, chúng ta hãy xuất phát ngay nhé."
            },
            {
                "ja": "合格できるかどうかは、あなたの努力次第です。",
                "vi": "Có thi đỗ được hay không là tùy thuộc vào nỗ lực của chính bạn."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜か〜ないかのうちに",
        "reading_kana": "〜か〜ないかのうちに",
        "meaning_vi": "Vừa mới kịp ~ xong thì ngay lập tức ~",
        "formation_rule": "Vる・Vた + か + Vない + かのうちに",
        "explanation_vi": "Nhấn mạnh khoảng thời gian gần như bằng 0 giữa hai sự việc nối tiếp nhau bất ngờ.",
        "examples": [
            {
                "ja": "ベルが鳴るか鳴らないかのうちに、生徒たちは教室を飛び出した。",
                "vi": "Chuông vừa mới reo lên một cái là học sinh đã ùa ra khỏi lớp ngay."
            },
            {
                "ja": "ベッドに入ったか入らないかのうちに眠ってしまった。",
                "vi": "Vừa mới đặt lưng lên giường là ngủ thiếp đi ngay lập tức."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜によると / 〜によれば",
        "reading_kana": "〜によると / 〜によれば",
        "meaning_vi": "Theo như ~ (dẫn nguồn thông tin)",
        "formation_rule": "N + によると / によれば + （〜そうだ・〜とのことだ）",
        "explanation_vi": "Dẫn nguồn tin tức từ báo chí, dự báo thời tiết, lời kể của ai đó; cuối câu thường kết thúc bằng thể truyền đạt.",
        "examples": [
            {
                "ja": "新聞によると、来月から電気代が上がるそうだ。",
                "vi": "Theo báo đưa tin thì nghe nói từ tháng sau tiền điện sẽ tăng."
            },
            {
                "ja": "天気予報によれば、明日は全国的に晴れるらしい。",
                "vi": "Theo dự báo thời tiết thì có vẻ ngày mai trời sẽ nắng trên toàn quốc."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜て初めて",
        "reading_kana": "〜てはじめて",
        "meaning_vi": "Sau khi trải qua ~ thì lần đầu tiên mới nhận ra ~",
        "formation_rule": "Vて + 初めて",
        "explanation_vi": "Nhấn mạnh trước thời điểm trải nghiệm A thì chưa hề biết hay cảm nhận được B.",
        "examples": [
            {
                "ja": "病気になって初めて、健康のありがたみがわかった。",
                "vi": "Sau khi bị ốm rồi tôi mới lần đầu tiên hiểu được giá trị của sức khỏe."
            },
            {
                "ja": "日本へ来て初めて、本物の桜を見た。",
                "vi": "Sang Nhật rồi tôi mới lần đầu được ngắm hoa anh đào thật."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ふりをする",
        "reading_kana": "〜ふりをする",
        "meaning_vi": "Giả vờ làm ~ / giả bộ như ~",
        "formation_rule": "Thể thông thường (Aなな・Nの) + ふりをする",
        "explanation_vi": "Cố tình hành động khác với sự thật bên trong để che giấu người khác.",
        "examples": [
            {
                "ja": "本当は知っているのに、知らないふりをした。",
                "vi": "Thực ra biết rõ thế mà lại giả vờ như không biết."
            },
            {
                "ja": "母が部屋に来たので、急いで寝ているふりをした。",
                "vi": "Thấy mẹ vào phòng nên tôi vội giả vờ đang ngủ."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜かのようだ / 〜かのように",
        "reading_kana": "〜かのようだ",
        "meaning_vi": "Cứ như thể là ~ vậy (so sánh ví von dù không phải thật)",
        "formation_rule": "Thể thông thường (Aなな・Nである) + かのようだ",
        "explanation_vi": "Diễn tả ấn tượng sống động giống hệt một sự việc không có thật.",
        "examples": [
            {
                "ja": "彼はすべてを知っているかのように話している。",
                "vi": "Anh ta nói chuyện cứ như thể mình biết tuốt mọi thứ vậy."
            },
            {
                "ja": "真昼なのに、夜になったかのように空が暗くなった。",
                "vi": "Mới giữa trưa mà bầu trời tối sầm lại cứ như thể đã về đêm."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜そうもない / 〜そうにない",
        "reading_kana": "〜そうもない",
        "meaning_vi": "Trông có vẻ không thể nào ~ được",
        "formation_rule": "Vます (bỏ ます) + そうもない / そうにない",
        "explanation_vi": "Dạng phủ định của 「〜そうだ (様態)」 khi dự đoán sự việc gần như không có khả năng xảy ra.",
        "examples": [
            {
                "ja": "この雨はしばらくやみそうもないですね。",
                "vi": "Cơn mưa này trông có vẻ chưa tạnh ngay được đâu nhỉ."
            },
            {
                "ja": "仕事が多すぎて、今日中には終わりそうにない。",
                "vi": "Việc nhiều quá nên trông chẳng có vẻ gì là xong được trong hôm nay."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "決して〜ない",
        "reading_kana": "けっして〜ない",
        "meaning_vi": "Tuyệt đối không bao giờ ~",
        "formation_rule": "決して + Vない / Aくない / 〜ではない",
        "explanation_vi": "Phó từ nhấn mạnh phủ định tuyệt đối, thể hiện quyết tâm hoặc cam kết mạnh mẽ.",
        "examples": [
            {
                "ja": "今日のことは決して忘れません。",
                "vi": "Chuyện ngày hôm nay tôi tuyệt đối sẽ không bao giờ quên."
            },
            {
                "ja": "どんなことがあっても、決して諦めない。",
                "vi": "Dù có chuyện gì xảy ra cũng tuyệt đối không bỏ cuộc."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "別に〜ない",
        "reading_kana": "べつに〜ない",
        "meaning_vi": "Cũng không hẳn là ~ / không có gì đặc biệt",
        "formation_rule": "別に + Vない / Aくない / 〜わけではない",
        "explanation_vi": "Phó từ đi kèm phủ định để giảm nhẹ hoặc phủ nhận sự tồn tại của vấn đề đặc biệt.",
        "examples": [
            {
                "ja": "「何か用事がありますか」「いいえ、別にありません」",
                "vi": "'Bạn có việc gì à?' 'Không, cũng chẳng có gì đặc biệt đâu.'"
            },
            {
                "ja": "高いからといって、別に美味しいわけではない。",
                "vi": "Không phải cứ đắt tiền là ngon xuất sắc gì đâu."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜てごらん",
        "reading_kana": "〜てごらん",
        "meaning_vi": "Thử làm ~ xem đi (nhẹ nhàng khuyên người dưới/bạn bè)",
        "formation_rule": "Vて + ごらん（なさい）",
        "explanation_vi": "Tương đương 「てみてください」 nhưng thân mật hơn, thường dùng với trẻ em, học sinh hoặc người thân.",
        "examples": [
            {
                "ja": "怖がらないで、自分でやってごらん。",
                "vi": "Đừng sợ, thử tự mình làm xem nào."
            },
            {
                "ja": "このお菓子、美味しいから食べてごらんなさい。",
                "vi": "Bánh này ngon lắm, ăn thử xem đi con."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "〜ことは〜が",
        "reading_kana": "〜ことは〜が",
        "meaning_vi": "Tuy đúng là ~ thật đấy nhưng mà ~",
        "formation_rule": "Vる・Vた + ことは + Vる・Vた + が | Aい・Aな + ことは + Aい・Aな + が",
        "explanation_vi": "Lặp lại cùng một động từ/tính từ ở hai bên 「ことは」 để thừa nhận một thực tế nhưng nêu thêm điểm hạn chế phía sau.",
        "examples": [
            {
                "ja": "この辞書は便利なことは便利だが、重くて持ち歩けない。",
                "vi": "Cuốn từ điển này tiện thì đúng là tiện thật nhưng nặng quá không mang theo được."
            },
            {
                "ja": "彼の気持ちはわかることはわかるが、賛成はできない。",
                "vi": "Tâm trạng của anh ấy hiểu thì tôi cũng hiểu đấy nhưng tôi không thể tán thành được."
            }
        ],
        "jlpt_level": "N3"
    },
    {
        "pattern_ja": "ところが",
        "reading_kana": "ところが",
        "meaning_vi": "Thế nhưng mà (trái ngược hoàn toàn với dự đoán)",
        "formation_rule": "Câu 1。ところが、Câu 2",
        "explanation_vi": "Liên từ chuyển ý bất ngờ: kết quả ở câu sau hoàn toàn trái ngược với những gì được mong đợi hay dự báo ở câu trước.",
        "examples": [
            {
                "ja": "明日は晴れると思っていた。ところが、朝から大雨になった。",
                "vi": "Tôi cứ tưởng ngày mai trời sẽ nắng. Thế nhưng mà từ sáng lại đổ mưa to."
            },
            {
                "ja": "簡単に解けると思った。ところが、やってみると非常に難しかった。",
                "vi": "Tưởng rằng giải dễ ợt. Ấy thế mà làm thử mới thấy cực kỳ khó."
            }
        ],
        "jlpt_level": "N3"
    }
]
