define(['marionette', 'backgrid'], function(Marionette, Backgrid) {
    
  
    return {
        ClickableRow: Backgrid.Row.extend({
            events: {
                'click': 'onClick',
            },
            
            onClick: function(e) {
                if ($(e.target).is('i') || $(e.target).is('a') || $(e.target).hasClass('editable')) return
                if (this.cookie && this.model.get('PROP')) app.cookie(this.model.get('PROP'))
                app.trigger(this.event, this.model.get(this.argument))
            },
        }),
        
        TemplateCell: Backgrid.Cell.extend({
            render: function() {
                this.$el.empty();

                if (!this.column.get('test') || (this.column.get('test') && this.model.get(this.column.get('test')))) {
                    
                    var temp = _.isFunction(this.getTemplate) ? _.result(this, 'getTemplate') : this.column.get('template')
                    var t = _.isFunction(temp) ? temp : _.template(temp)

                    var data = _.extend({}, this.model.toJSON(), { APIURL: app.apiurl })
                    this.$el.html(t(data))
                }
                
                this.delegateEvents();
                return this;
            }
        }),
        
        
        HTMLCell: Backgrid.Cell.extend({
            render: function(column) {
                this.$el.empty();
                this.$el.html(this.model.get(this.column.get('name')));
                if (!this.column.get('center')) this.$el.addClass('la')
                this.delegateEvents();
                return this;
            }
        }),
        
    }
    
})
    