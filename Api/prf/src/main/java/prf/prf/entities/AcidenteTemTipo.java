package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "acidente_tem_tipo")
@Data
public class AcidenteTemTipo {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_tem_tipo")
    private Long id;

    @Column(name = "ordem")
    private Integer ordem;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "id_acidente")
    private Acidente acidente;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "id_tipo")
    private TipoAcidente tipoAcidente;

}
